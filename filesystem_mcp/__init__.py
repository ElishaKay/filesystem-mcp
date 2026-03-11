"""
filesystem-mcp - Model Context Protocol server for file system operations
"""

import argparse
import json
import os
import glob
import shutil
from pathlib import Path
from datetime import datetime
from typing import Any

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
    
    def __init__(self, root_directory: str = ".", allow_write: bool = True):
        self.root = Path(root_directory).resolve()
        self.allow_write = allow_write
        self.server = Server("filesystem-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Set up MCP request handlers"""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            tools = [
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
                    description="List files and directories with metadata",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path to directory"},
                            "show_hidden": {"type": "boolean", "description": "Show hidden files", "default": False}
                        },
                        "required": ["path"]
                    }
                ),
                Tool(
                    name="search_files",
                    description="Search files by glob pattern",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "pattern": {"type": "string", "description": "Glob pattern (e.g., *.py, **/*.js)"},
                            "path": {"type": "string", "description": "Base path to search from", "default": "."}
                        },
                        "required": ["pattern"]
                    }
                ),
                Tool(
                    name="get_file_info",
                    description="Get detailed file metadata",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path to file"}
                        },
                        "required": ["path"]
                    }
                ),
            ]
            
            if self.allow_write:
                tools.extend([
                    Tool(
                        name="write_file",
                        description="Create or write to a file",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "path": {"type": "string", "description": "Relative path to file"},
                                "content": {"type": "string", "description": "Content to write"},
                                "append": {"type": "boolean", "description": "Append to file instead of overwriting", "default": False}
                            },
                            "required": ["path", "content"]
                        }
                    ),
                    Tool(
                        name="delete_file",
                        description="Delete a file or directory",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "path": {"type": "string", "description": "Relative path to delete"},
                                "recursive": {"type": "boolean", "description": "Delete directories recursively", "default": False}
                            },
                            "required": ["path"]
                        }
                    ),
                    Tool(
                        name="create_directory",
                        description="Create a new directory",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "path": {"type": "string", "description": "Relative path to directory"}
                            },
                            "required": ["path"]
                        }
                    ),
                    Tool(
                        name="copy_file",
                        description="Copy a file or directory",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "source": {"type": "string", "description": "Source path"},
                                "destination": {"type": "string", "description": "Destination path"}
                            },
                            "required": ["source", "destination"]
                        }
                    ),
                    Tool(
                        name="move_file",
                        description="Move or rename a file or directory",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "source": {"type": "string", "description": "Source path"},
                                "destination": {"type": "string", "description": "Destination path"}
                            },
                            "required": ["source", "destination"]
                        }
                    ),
                ])
            
            return tools
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
            if not self.allow_write and name in ["write_file", "delete_file", "create_directory", "copy_file", "move_file"]:
                return [TextContent(type="text", text="Error: Write operations are disabled")]
            
            try:
                if name == "read_file":
                    return self._read_file(arguments["path"])
                elif name == "list_directory":
                    return self._list_directory(arguments.get("path", "."), arguments.get("show_hidden", False))
                elif name == "write_file":
                    return self._write_file(arguments["path"], arguments["content"], arguments.get("append", False))
                elif name == "delete_file":
                    return self._delete_file(arguments["path"], arguments.get("recursive", False))
                elif name == "search_files":
                    return self._search_files(arguments["pattern"], arguments.get("path", "."))
                elif name == "get_file_info":
                    return self._get_file_info(arguments["path"])
                elif name == "create_directory":
                    return self._create_directory(arguments["path"])
                elif name == "copy_file":
                    return self._copy_file(arguments["source"], arguments["destination"])
                elif name == "move_file":
                    return self._move_file(arguments["source"], arguments["destination"])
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
        
        # Limit file size to 1MB
        if file_path.stat().st_size > 1024 * 1024:
            content = f"File too large: {file_path.stat().st_size} bytes (max 1MB)"
        else:
            content = file_path.read_text(encoding="utf-8")
        
        return [TextContent(type="text", text=content)]
    
    def _list_directory(self, path: str = ".", show_hidden: bool = False) -> list[TextContent]:
        """List directory contents with metadata"""
        dir_path = self._resolve_path(path)
        if not dir_path.exists():
            raise FileNotFoundError(f"Directory not found: {path}")
        if not dir_path.is_dir():
            raise ValueError(f"Path is not a directory: {path}")
        
        items = []
        for item in sorted(dir_path.iterdir()):
            if not show_hidden and item.name.startswith('.'):
                continue
            
            item_type = "📁" if item.is_dir() else "📄"
            size = item.stat().st_size if item.is_file() else 0
            size_str = f" {size:>10} B" if item.is_file() else ""
            items.append(f"{item_type} {item.name}{size_str}")
        
        return [TextContent(type="text", text="\n".join(items))]
    
    def _write_file(self, path: str, content: str, append: bool = False) -> list[TextContent]:
        """Write content to file"""
        file_path = self._resolve_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        mode = "a" if append else "w"
        with open(file_path, mode, encoding="utf-8") as f:
            f.write(content)
        
        action = "Appended to" if append else "Written to"
        return [TextContent(type="text", text=f"✅ {action} {path} ({len(content)} bytes)")]
    
    def _delete_file(self, path: str, recursive: bool = False) -> list[TextContent]:
        """Delete file or directory"""
        file_path = self._resolve_path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Path not found: {path}")
        
        if file_path.is_dir():
            if recursive:
                shutil.rmtree(file_path)
            else:
                file_path.rmdir()
        else:
            file_path.unlink()
        
        return [TextContent(type="text", text=f"✅ Deleted {path}")]
    
    def _search_files(self, pattern: str, path: str = ".") -> list[TextContent]:
        """Search files by glob pattern"""
        base_path = self._resolve_path(path)
        search_pattern = base_path / pattern
        matches = glob.glob(str(search_pattern), recursive=True)
        
        if not matches:
            return [TextContent(type="text", text="No files found")]
        
        results = []
        for m in matches[:100]:
            p = Path(m)
            if p.is_file():
                rel_path = p.relative_to(self.root).as_posix()
                results.append(f"📄 {rel_path}")
        
        return [TextContent(type="text", text="\n".join(results) if results else "No files found")]
    
    def _get_file_info(self, path: str) -> list[TextContent]:
        """Get detailed file metadata"""
        file_path = self._resolve_path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        stat = file_path.stat()
        modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        
        info = f"""📄 File: {file_path.name}
📍 Path: {file_path.relative_to(self.root)}
📏 Size: {stat.st_size:,} bytes
🕐 Modified: {modified}
📂 Type: {"Directory" if file_path.is_dir() else "File"}
🔒 Read: {'Yes' if os.access(file_path, os.R_OK) else 'No'}
✏️ Write: {'Yes' if os.access(file_path, os.W_OK) else 'No'}"""
        
        return [TextContent(type="text", text=info)]
    
    def _create_directory(self, path: str) -> list[TextContent]:
        """Create a new directory"""
        dir_path = self._resolve_path(path)
        dir_path.mkdir(parents=True, exist_ok=True)
        return [TextContent(type="text", text=f"✅ Created directory {path}")]
    
    def _copy_file(self, source: str, destination: str) -> list[TextContent]:
        """Copy file or directory"""
        src = self._resolve_path(source)
        dst = self._resolve_path(destination)
        
        if not src.exists():
            raise FileNotFoundError(f"Source not found: {source}")
        
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        
        return [TextContent(type="text", text=f"✅ Copied {source} to {destination}")]
    
    def _move_file(self, source: str, destination: str) -> list[TextContent]:
        """Move or rename file or directory"""
        src = self._resolve_path(source)
        dst = self._resolve_path(destination)
        
        if not src.exists():
            raise FileNotFoundError(f"Source not found: {source}")
        
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        
        return [TextContent(type="text", text=f"✅ Moved {source} to {destination}")]
    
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
    parser.add_argument("--readonly", "-r", action="store_true", help="Disable write operations")
    args = parser.parse_args()
    
    server = FileSystemServer(args.directory, allow_write=not args.readonly)
    print(f"🚀 Filesystem MCP server running at: {os.path.abspath(args.directory)}")
    print(f"📝 Write operations: {'disabled' if args.readonly else 'enabled'}")
    
    import asyncio
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
