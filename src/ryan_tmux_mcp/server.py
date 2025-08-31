#!/usr/bin/env python3
"""Ryan's tmux MCP server implementation."""

import asyncio
import json
import subprocess
from typing import Any, Dict, List, Optional, Union

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    LoggingLevel
)
import mcp.types as types


class TmuxMCPServer:
    """MCP server for tmux operations."""
    
    def __init__(self):
        self.server = Server("ryan-tmux-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Set up MCP handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available tmux tools."""
            return [
                Tool(
                    name="list-sessions",
                    description="List all tmux sessions",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="find-session",
                    description="Find tmux sessions by pattern",
                    inputSchema={
                        "type": "object", 
                        "properties": {
                            "pattern": {
                                "type": "string",
                                "description": "Pattern to search for in session names"
                            }
                        },
                        "required": ["pattern"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="list-panes",
                    description="List all panes across all sessions",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "session": {
                                "type": "string",
                                "description": "Optional session name to filter panes"
                            }
                        },
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="capture-panes", 
                    description="Capture content from multiple panes",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "session": {
                                "type": "string",
                                "description": "Session name"
                            },
                            "window": {
                                "type": "string", 
                                "description": "Optional window identifier"
                            }
                        },
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="arrange-panes",
                    description="Arrange panes in a window with a specific layout",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "Target window (session:window)"
                            },
                            "layout": {
                                "type": "string",
                                "description": "Layout type (even-horizontal, even-vertical, main-horizontal, main-vertical, tiled)"
                            }
                        },
                        "required": ["target", "layout"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="list-windows",
                    description="List windows in a session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "session": {
                                "type": "string",
                                "description": "Session name"
                            }
                        },
                        "required": ["session"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="capture-pane",
                    description="Capture content from a specific pane",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "Target pane (session:window.pane)"
                            },
                            "print_contents": {
                                "type": "boolean",
                                "description": "Print visible contents only",
                                "default": True
                            }
                        },
                        "required": ["target"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="create-session",
                    description="Create a new tmux session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Session name"
                            },
                            "detached": {
                                "type": "boolean",
                                "description": "Create session in detached mode",
                                "default": True
                            },
                            "command": {
                                "type": "string",
                                "description": "Optional command to run in session"
                            }
                        },
                        "required": ["name"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="execute-command",
                    description="Send keys/command to a tmux pane",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string", 
                                "description": "Target pane (session:window.pane)"
                            },
                            "command": {
                                "type": "string",
                                "description": "Command to execute"
                            },
                            "enter": {
                                "type": "boolean",
                                "description": "Send Enter key after command",
                                "default": True
                            }
                        },
                        "required": ["target", "command"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="set-prompt",
                    description="Set a custom prompt in a pane",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "Target pane (session:window.pane)"
                            },
                            "prompt": {
                                "type": "string",
                                "description": "Prompt string to set"
                            }
                        },
                        "required": ["target", "prompt"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="get-command-result",
                    description="Execute command and capture result from pane",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "Target pane (session:window.pane)"
                            },
                            "command": {
                                "type": "string", 
                                "description": "Command to execute"
                            },
                            "timeout": {
                                "type": "number",
                                "description": "Timeout in seconds",
                                "default": 5
                            }
                        },
                        "required": ["target", "command"],
                        "additionalProperties": False
                    }
                ),
                Tool(
                    name="decorate-pane",
                    description="Add visual decoration/title to a pane",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "Target pane (session:window.pane)"
                            },
                            "title": {
                                "type": "string",
                                "description": "Title/decoration for the pane"
                            }
                        },
                        "required": ["target", "title"],
                        "additionalProperties": False
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[types.TextContent | types.ImageContent | types.EmbeddedResource]:
            """Handle tool calls."""
            
            if name == "list-sessions":
                return await self._list_sessions()
            elif name == "find-session":
                return await self._find_session(arguments["pattern"])
            elif name == "list-panes":
                return await self._list_panes(arguments.get("session"))
            elif name == "capture-panes":
                return await self._capture_panes(arguments.get("session"), arguments.get("window"))
            elif name == "arrange-panes":
                return await self._arrange_panes(arguments["target"], arguments["layout"])
            elif name == "list-windows":
                return await self._list_windows(arguments["session"])
            elif name == "capture-pane":
                return await self._capture_pane(arguments["target"], arguments.get("print_contents", True))
            elif name == "create-session":
                return await self._create_session(arguments["name"], arguments.get("detached", True), arguments.get("command"))
            elif name == "execute-command":
                return await self._execute_command(arguments["target"], arguments["command"], arguments.get("enter", True))
            elif name == "set-prompt":
                return await self._set_prompt(arguments["target"], arguments["prompt"])
            elif name == "get-command-result":
                return await self._get_command_result(arguments["target"], arguments["command"], arguments.get("timeout", 5))
            elif name == "decorate-pane":
                return await self._decorate_pane(arguments["target"], arguments["title"])
            else:
                raise ValueError(f"Unknown tool: {name}")

    async def _run_tmux_command(self, args: List[str]) -> str:
        """Run a tmux command and return the output."""
        try:
            result = subprocess.run(["tmux"] + args, capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            raise ValueError(f"tmux command failed: {e.stderr}")

    async def _list_sessions(self) -> List[TextContent]:
        """List all tmux sessions."""
        output = await self._run_tmux_command(["list-sessions", "-F", "#{session_name}: #{session_windows} windows (created #{session_created_string}) #{?session_attached,(attached),}"])
        return [TextContent(type="text", text=output)]

    async def _find_session(self, pattern: str) -> List[TextContent]:
        """Find sessions matching pattern.""" 
        sessions = await self._run_tmux_command(["list-sessions", "-F", "#{session_name}"])
        matching = [s for s in sessions.split('\n') if pattern in s]
        return [TextContent(type="text", text='\n'.join(matching))]

    async def _list_panes(self, session: Optional[str] = None) -> List[TextContent]:
        """List panes, optionally filtered by session."""
        args = ["list-panes", "-a", "-F", "#{session_name}:#{window_index}.#{pane_index} (#{pane_width}x#{pane_height}) [#{pane_title}]"]
        if session:
            args = ["list-panes", "-t", session, "-F", "#{session_name}:#{window_index}.#{pane_index} (#{pane_width}x#{pane_height}) [#{pane_title}]"]
        
        output = await self._run_tmux_command(args)
        return [TextContent(type="text", text=output)]

    async def _capture_panes(self, session: Optional[str] = None, window: Optional[str] = None) -> List[TextContent]:
        """Capture content from multiple panes."""
        if session and window:
            target = f"{session}:{window}"
            panes_output = await self._run_tmux_command(["list-panes", "-t", target, "-F", "#{pane_index}"])
            panes = panes_output.split('\n')
            
            results = []
            for pane in panes:
                if pane.strip():
                    pane_target = f"{target}.{pane}"
                    content = await self._run_tmux_command(["capture-pane", "-t", pane_target, "-p"])
                    results.append(f"=== Pane {pane_target} ===\n{content}")
            
            return [TextContent(type="text", text='\n\n'.join(results))]
        elif session:
            windows_output = await self._run_tmux_command(["list-windows", "-t", session, "-F", "#{window_index}"])
            windows = windows_output.split('\n')
            
            results = []
            for window_idx in windows:
                if window_idx.strip():
                    window_target = f"{session}:{window_idx}"
                    panes_output = await self._run_tmux_command(["list-panes", "-t", window_target, "-F", "#{pane_index}"])
                    panes = panes_output.split('\n')
                    
                    for pane in panes:
                        if pane.strip():
                            pane_target = f"{window_target}.{pane}"
                            content = await self._run_tmux_command(["capture-pane", "-t", pane_target, "-p"])
                            results.append(f"=== Pane {pane_target} ===\n{content}")
            
            return [TextContent(type="text", text='\n\n'.join(results))]
        else:
            raise ValueError("Must specify at least session")

    async def _arrange_panes(self, target: str, layout: str) -> List[TextContent]:
        """Arrange panes with specified layout."""
        await self._run_tmux_command(["select-layout", "-t", target, layout])
        return [TextContent(type="text", text=f"Layout '{layout}' applied to {target}")]

    async def _list_windows(self, session: str) -> List[TextContent]:
        """List windows in a session."""
        output = await self._run_tmux_command(["list-windows", "-t", session, "-F", "#{window_index}: #{window_name}* (#{window_panes} panes) [#{window_width}x#{window_height}] [layout #{window_layout}] @#{window_id} #{?window_active,(active),}"])
        return [TextContent(type="text", text=output)]

    async def _capture_pane(self, target: str, print_contents: bool = True) -> List[TextContent]:
        """Capture content from a specific pane."""
        args = ["capture-pane", "-t", target]
        if print_contents:
            args.append("-p")
        else:
            args.extend(["-S", "-"])
            
        output = await self._run_tmux_command(args)
        return [TextContent(type="text", text=output)]

    async def _create_session(self, name: str, detached: bool = True, command: Optional[str] = None) -> List[TextContent]:
        """Create a new tmux session."""
        args = ["new-session", "-s", name]
        if detached:
            args.append("-d")
        if command:
            args.append(command)
            
        await self._run_tmux_command(args)
        return [TextContent(type="text", text=f"Session '{name}' created")]

    async def _execute_command(self, target: str, command: str, enter: bool = True) -> List[TextContent]:
        """Send command to a tmux pane."""
        keys = command
        if enter:
            keys += " C-m"
            
        await self._run_tmux_command(["send-keys", "-t", target, keys])
        return [TextContent(type="text", text=f"Command sent to {target}: {command}")]

    async def _set_prompt(self, target: str, prompt: str) -> List[TextContent]:
        """Set custom prompt in a pane."""
        command = f'export PS1="{prompt}"'
        await self._run_tmux_command(["send-keys", "-t", target, command, "C-m"])
        return [TextContent(type="text", text=f"Prompt set for {target}: {prompt}")]

    async def _get_command_result(self, target: str, command: str, timeout: float = 5) -> List[TextContent]:
        """Execute command and capture result."""
        # Send command
        await self._run_tmux_command(["send-keys", "-t", target, command, "C-m"])
        
        # Wait a bit for command to execute
        await asyncio.sleep(min(timeout, 1))
        
        # Capture result
        output = await self._run_tmux_command(["capture-pane", "-t", target, "-p"])
        return [TextContent(type="text", text=output)]

    async def _decorate_pane(self, target: str, title: str) -> List[TextContent]:
        """Add title/decoration to a pane."""
        await self._run_tmux_command(["select-pane", "-t", target, "-T", title])
        return [TextContent(type="text", text=f"Pane {target} decorated with title: {title}")]

    async def run(self):
        """Run the MCP server."""
        # Import here to avoid issues with event loop
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="ryan-tmux-mcp",
                    server_version="0.1.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )


def main():
    """Main entry point."""
    server = TmuxMCPServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()