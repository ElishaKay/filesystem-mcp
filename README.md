# 📂 filesystem-mcp

Model Context Protocol (MCP) server for file system operations. Enable AI assistants to read, write, and manage files on your local system.

## 🚀 Features

- 📖 Read files and directories
- ✏️ Create and write files
- 🔍 Search files by pattern
- 📊 Get file metadata
- 🗑️ Delete files and directories

## 📦 Installation

```bash
pip install filesystem-mcp
```

## 🔧 Usage

### CLI Mode

```bash
# Start the MCP server
filesystem-mcp --directory /path/to/your/project
```

### In Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "filesystem-mcp",
      "args": ["--directory", "/path/to/your/project"]
    }
  }
}
```

## 🛠️ Available Tools

| Tool | Description |
|------|-------------|
| `read_file` | Read contents of a file |
| `list_directory` | List files in a directory |
| `write_file` | Create or update a file |
| `delete_file` | Delete a file |
| `search_files` | Search files by glob pattern |
| `get_file_info` | Get file metadata |

## 📝 Example

```python
from filesystem_mcp import FileSystemServer

server = FileSystemServer(root_directory="/path/to/project")
server.run()
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT License
