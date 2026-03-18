#!/usr/bin/env python3
"""
反向 Shell 代理 - 服务端 (运行在云服务器)

用法:
    python server.py --port 8888
"""

import asyncio
import json
import sys
import argparse
from datetime import datetime
from typing import Optional, Dict
from dataclasses import dataclass


@dataclass
class ClientInfo:
    """客户端信息"""
    client_id: str
    addr: str
    connected_at: datetime
    last_activity: datetime
    status: str = "connected"


class ReverseShellServer:
    """反向 Shell 代理服务端"""
    
    def __init__(self, port: int = 8888):
        self.port = port
        self.clients: Dict[str, asyncio.StreamWriter] = {}
        self.client_info: Dict[str, ClientInfo] = {}
        self.current_client: Optional[str] = None
        self.command_queue = asyncio.Queue()
        self.response_queue = asyncio.Queue()
        
    async def start(self):
        """启动服务端"""
        print(f"[*] 启动反向 Shell 代理服务端")
        print(f"[*] 监听端口: {self.port}")
        print(f"[*] 等待 PC 客户端连接...")
        print(f"[*] 提示: PC 端运行: python client.py --server <云服务器IP> --port {self.port}\n")
        
        await asyncio.gather(
            self.start_listener(),
            self.command_handler(),
            self.interactive_shell()
        )
    
    async def start_listener(self):
        """启动监听服务"""
        server = await asyncio.start_server(
            self.handle_client, '0.0.0.0', self.port
        )
        async with server:
            await server.serve_forever()
    
    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """处理客户端连接"""
        addr = writer.get_extra_info('peername')
        client_id = f"{addr[0]}:{addr[1]}"
        
        print(f"\n[+] 客户端连接: {client_id}")
        
        self.clients[client_id] = writer
        self.client_info[client_id] = ClientInfo(
            client_id=client_id, addr=client_id,
            connected_at=datetime.now(), last_activity=datetime.now()
        )
        
        if not self.current_client:
            self.current_client = client_id
            print(f"[*] 当前活动客户端: {client_id}")
        
        print(f"\n{self.prompt()}", end='', flush=True)
        
        try:
            while True:
                data = await reader.readline()
                if not data:
                    break
                
                try:
                    response = json.loads(data.decode().strip())
                    await self.response_queue.put({
                        'client_id': client_id, 'response': response
                    })
                    self.client_info[client_id].last_activity = datetime.now()
                except json.JSONDecodeError:
                    pass
        except Exception as e:
            print(f"\n[!] 客户端错误: {e}")
        finally:
            print(f"\n[-] 客户端断开: {client_id}")
            self.remove_client(client_id)
            print(f"\n{self.prompt()}", end='', flush=True)
    
    def remove_client(self, client_id: str):
        """移除客户端"""
        if client_id in self.clients:
            del self.clients[client_id]
        if client_id in self.client_info:
            self.client_info[client_id].status = "disconnected"
        if self.current_client == client_id:
            available = list(self.clients.keys())
            self.current_client = available[0] if available else None
    
    def prompt(self) -> str:
        """生成提示符"""
        client = self.current_client or 'none'
        return f"shell({client})> "
    
    async def command_handler(self):
        """处理命令队列"""
        while True:
            try:
                cmd_data = await self.command_queue.get()
                client_id = cmd_data.get('client_id') or self.current_client
                command = cmd_data['command']
                
                if not client_id or client_id not in self.clients:
                    await self.response_queue.put({
                        'client_id': client_id,
                        'response': {'error': 'Client not connected', 'stdout': '', 'stderr': '', 'returncode': -1}
                    })
                    continue
                
                writer = self.clients[client_id]
                cmd_packet = json.dumps({
                    'command': command,
                    'timestamp': datetime.now().isoformat()
                }) + '\n'
                
                writer.write(cmd_packet.encode())
                await writer.drain()
                self.client_info[client_id].status = "busy"
            except Exception as e:
                print(f"[!] 命令处理错误: {e}")
    
    async def interactive_shell(self):
        """交互式 Shell"""
        await asyncio.sleep(0.5)
        
        print("\n[*] 交互式 Shell 已启动")
        print("[*] 命令:")
        print("    clients          - 列出客户端")
        print("    use <client_id>  - 切换客户端")
        print("    exit             - 退出")
        print("    <命令>           - 在客户端执行\n")
        
        while True:
            try:
                print(self.prompt(), end='', flush=True)
                
                loop = asyncio.get_event_loop()
                command = await loop.run_in_executor(None, input)
                command = command.strip()
                
                if not command:
                    continue
                
                if command == 'exit':
                    print("[*] 退出中...")
                    break
                
                elif command == 'clients':
                    print("\n[*] 已连接客户端:")
                    for cid, info in self.client_info.items():
                        marker = " *" if cid == self.current_client else ""
                        print(f"    {cid} [{info.status}]{marker}")
                    continue
                
                elif command.startswith('use '):
                    cid = command[4:].strip()
                    if cid in self.clients:
                        self.current_client = cid
                        print(f"[*] 切换到: {cid}")
                    else:
                        print(f"[!] 客户端不存在: {cid}")
                    continue
                
                if not self.current_client:
                    print("[!] 没有可用客户端")
                    continue
                
                await self.command_queue.put({
                    'client_id': self.current_client, 'command': command
                })
                
                try:
                    result = await asyncio.wait_for(self.response_queue.get(), timeout=30.0)
                    response = result['response']
                    
                    if response.get('stdout'):
                        print(response['stdout'], end='')
                    if response.get('stderr'):
                        print(response['stderr'], end='', file=sys.stderr)
                    if response.get('error'):
                        print(f"[!] Error: {response['error']}")
                    
                    if result['client_id'] in self.client_info:
                        self.client_info[result['client_id']].status = "connected"
                        
                except asyncio.TimeoutError:
                    print("[!] 命令超时")
                    
            except EOFError:
                break
            except KeyboardInterrupt:
                print("\n[*] 使用 'exit' 退出")


def main():
    parser = argparse.ArgumentParser(description='反向 Shell 代理服务端')
    parser.add_argument('--port', '-p', type=int, default=8888, help='监听端口 (默认: 8888)')
    args = parser.parse_args()
    
    server = ReverseShellServer(port=args.port)
    
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        print("\n[*] 服务端已停止")


if __name__ == '__main__':
    main()