import asyncio
import json
import sys
from contextlib import AsyncExitStack
from dotenv import load_dotenv
from openai import AsyncOpenAI
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()
llm = AsyncOpenAI()

MCP_SERVERS = {
    "crypto": StdioServerParameters(command=sys.executable, args=["servers/crypto_server.py"]),
    "notes": StdioServerParameters(command=sys.executable, args=["servers/notes_server.py"]),
}


class MultiServerAgent:
    def __init__(self):
        self.exit_stack = AsyncExitStack()
        self.clients: dict[str, Client] = {}
        self.tool_to_server: dict[str, str] = {}
        self.available_tools: list[dict] = []

    async def connect_servers(self):
        for server_name, params in MCP_SERVERS.items():
            # MCP v2 Client wraps the transport directly and handles initialization
            client = await self.exit_stack.enter_async_context(Client(stdio_client(params)))
            self.clients[server_name] = client

            response = await client.list_tools()
            for tool in response.tools:
                self.tool_to_server[tool.name] = server_name
                self.available_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        # Changed from inputSchema to input_schema in MCP v2
                        "parameters": tool.input_schema,
                    },
                })
        print(
            f"Connected to {len(self.clients)} MCP servers. Loaded {len(self.available_tools)} tools.")

    async def run_task(self, user_prompt: str) -> str:
        messages = [
            {"role": "system", "content": "You are a helpful assistant with access to external APIs and local notes."},
            {"role": "user", "content": user_prompt},
        ]

        while True:
            response = await llm.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=self.available_tools,
            )
            message = response.choices[0].message
            messages.append(message)

            if not message.tool_calls:
                return message.content

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                server_name = self.tool_to_server[tool_name]
                client = self.clients[server_name]

                print(f"-> Calling [{server_name}] {tool_name}({tool_args})")
                result = await client.call_tool(tool_name, tool_args)
                tool_output = result.content[0].text if result.content else "No output"

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_output,
                })

    async def cleanup(self):
        await self.exit_stack.aclose()


async def main():
    agent = MultiServerAgent()
    try:
        await agent.connect_servers()
        prompt = (
            "Check the current price of Bitcoin and Solana in SGD. "
            "Then save a brief summary note titled 'Daily Crypto Check' with those prices."
        )
        final_answer = await agent.run_task(prompt)
        print(f"\nAgent Response:\n{final_answer}")
    finally:
        await agent.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
