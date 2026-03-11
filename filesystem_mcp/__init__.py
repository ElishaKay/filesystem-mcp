"""
filesystem-mcp - Model Context Protocol server for file system operations
"""

import argparse
import json
import os
import glob
from pathlib import Path
from typing import Any

# MCP SDK
try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Installing mcp package...")
    import subprocess
    subprocess.run(["pip", "install", "mcp"], check=True)
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent


class FileSystemServer:
    """MCP Server for file system operations"""
    
    def __init__(self, root_directory: str = "."):
        self.root = Path(root_directory).resolve()
        self.server = Server("filesystem-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Set up MCP request handlers"""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name="read_file",
                    description="Read contents of a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path to the file"}
                        },
                        "required": ["path"]
                    }
                ),
                Tool(
                    name="list_directory",
                    description="List files in a directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path to directory"}
                        },
                        "required": ["path"]
                    }
                ),
                Tool(
                    name="write_file",
                    description="Create or write to a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path to file"},
                            "content": {"type": "string", "description": "Content to write"}
                        },
                        "required": ["path", "content"]
                    }
                ),
                Tool(
                    name="search_files",
                    description="Search files by glob pattern",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "pattern": {"type": "string", "description": "Glob pattern (e.g., *.py)"}
                        },
                        "required": ["pattern"]
                    }
                ),
                Tool(
                    name="get_file_info",
                    description="Get file metadata",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path to file"}
                        },
                        "required": ["path"]
                    }
                ),
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
            try:
                if name == "read_file":
                    return self._read_file(arguments["path"])
                elif name == "list_directory":
                    return self._list_directory(arguments["path"])
                elif name == "write_file":
                    return self._write_file(arguments["path"], arguments["content"])
                elif name == "search_files":
                    return self._search_files(arguments["pattern"])
                elif name == "get_file_info":
                    return self._get_file_info(arguments["path"])
                else:
                    return [TextContent(type="text", text=f"Unknown tool: {name}")]
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]
    
    def _resolve_path(self, relative_path: str) -> Path:
        """Resolve relative path to absolute path within root"""
        path = (self.root / relative_path).resolve()
        if not str(path).startswith(str(self.root)):
            raise ValueError("Path outside root directory is not allowed")
        return path
    
    def _read_file(self, path: str) -> list[TextContent]:
        """Read file contents"""
        file_path = self._resolve_path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        if file_path.is_dir():
            raise ValueError(f"Path is a directory: {path}")
        
        content = file_path.read_text(encoding="utf-8")
        return [TextContent(type="text", text=content)]
    
    def _list_directory(self, path: str = ".") -> list[TextContent]:
        """List directory contents"""
        dir_path = self._resolve_path(path)
        if not dir_path.exists():
            raise FileNotFoundError(f"Directory not found: {path}")
        if not dir_path.is_dir():
            raise ValueError(f"Path is not a directory: {path}")
        
        items = []
        for item in sorted(dir_path.iterdir()):
            item_type = "📁" if item.is_dir() else "📄"
            items.append(f"{item_type} {item.name}")
        
        return [TextContent(type="text", text="\n".join(items))]
    
    def _write_file(self, path: str, content: str) -> list[TextContent]:
        """Write content to file"""
        file_path = self._resolve_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return [TextContent(type="text", text=f"✅ Written to {path}")]
    
    def _search_files(self, pattern: str) -> list[TextContent]:
        """Search files by glob pattern"""
        search_pattern = self.root / pattern
        matches = glob.glob(str(search_pattern))
        
        if not matches:
            return [TextContent(type="text", text="No files found")]
        
        results = [Path(m).relative_to(self.root).as_posix() for m in matches[:50]]
        return [TextContent(type="text", text="\n".join(results))]
    
    def _get_file_info(self, path: str) -> list[TextContent]:
        """Get file metadata"""
        file_path = self._resolve_path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        stat = file_path.stat()
        info = f"""📄 {file_path.name}
Size: {stat.st_size} bytes
Modified: {stat.st_mtime}
Is Directory: {file_path.is_dir()}
Is File: {file_path.is_file()}"""
        
        return [TextContent(type="text", text=info)]
    
    async def run(self):
        """Run the MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


def main():
    parser = argparse.ArgumentParser(description="Filesystem MCP Server")
    parser.add_argument("--directory", "-d", default=".", help="Root directory to serve")
    args = parser.parse_args()
    
    server = FileSystemServer(args.directory)
    print(f"🚀 Filesystem MCP server running at: {os.path.abspath(args.directory)}")
    
    import asyncio
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
