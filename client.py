#!/usr/bin/env python3
"""
反向 Shell 代理 - 客户端 (运行在 PC)

功能:
1. 主动连接到云服务器
2. 接收云服务器转发的命令
3. 在本地执行命令
4. 返回执行结果

用法:
    python client.py --server <云服务器IP> --port 8888
"""

import asyncio
import json
import sys
import argparse
import subprocess
import os
from datetime import datetime


class ReverseShellClient:
    """反向 Shell 代理客户端"""
    
    def __init__(self, server_host: str, server_port: int):
        self.server_host = server_host
        self.server_port = server_port
        self.reader: asyncio.StreamReader = None
        self.writer: asyncio.StreamWriter = None
        self.running = True
        
    async def start(self):
        """启动客户端"""
        print(f"[*] 反向 Shell 客户端启动")
        print(f"[*] 目标服务器: {self.server_host}:{self.server_port}")
        
        while self.running:
            try:
                await self.connect()
                await self.handle_commands()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[!] 连接错误: {e}")
                print(f"[*] 5秒后重连...")
                await asyncio.sleep(5)
    
    async def connect(self):
        """连接到服务器"""
        print(f"[*] 正在连接 {self.server_host}:{self.server_port}...")
        
        self.reader, self.writer = await asyncio.open_connection(
            self.server_host, self.server_port
        )
        
        addr = self.writer.get_extra_info('peername')
        print(f"[+] 已连接到服务器: {addr}")
        print(f"[*] 等待命令...")
    
    async def handle_commands(self):
        """处理来自服务器的命令"""
        while self.running:
            try:
                # 读取命令
                data = await self.reader.readline()
                if not data:
                    print("[!] 服务器断开连接")
                    break
                
                try:
                    cmd_packet = json.loads(data.decode().strip())
                    command = cmd_packet.get('command', '')
                    
                    if command:
                        print(f"[*] 收到命令: {command}")
                        result = await self.execute_command(command)
                        await self.send_response(result)
                        
                except json.JSONDecodeError as e:
                    print(f"[!] 无效的命令格式: {e}")
                    await self.send_response({
                        'error': f'Invalid JSON: {e}',
                        'stdout': '',
                        'stderr': '',
                        'returncode': -1
                    })
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[!] 命令处理错误: {e}")
                await self.send_response({
                    'error': str(e),
                    'stdout': '',
                    'stderr': '',
                    'returncode': -1
                })
    
    async def execute_command(self, command: str) -> dict:
        """在本地执行命令"""
        try:
            # 使用 subprocess 执行命令
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            
            # 等待命令完成，设置超时
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=25.0  # 25秒超时（小于服务器的30秒）
                )
                
                return {
                    'stdout': stdout.decode('utf-8', errors='replace'),
                    'stderr': stderr.decode('utf-8', errors='replace'),
                    'returncode': process.returncode,
                    'executed_at': datetime.now().isoformat()
                }
                
            except asyncio.TimeoutError:
                # 超时，尝试终止进程
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass
                
                return {
                    'error': 'Command execution timeout (25s)',
                    'stdout': '',
                    'stderr': '',
                    'returncode': -1
                }
                
        except Exception as e:
            return {
                'error': str(e),
                'stdout': '',
                'stderr': '',
                'returncode': -1
            }
    
    async def send_response(self, response: dict):
        """发送响应到服务器"""
        try:
            response_packet = json.dumps(response) + '\n'
            self.writer.write(response_packet.encode())
            await self.writer.drain()
        except Exception as e:
            print(f"[!] 发送响应失败: {e}")
    
    async def disconnect(self):
        """断开连接"""
        self.running = False
        if self.writer:
            self.writer.close()
            try:
                await self.writer.wait_closed()
            except:
                pass
        print("[*] 已断开连接")


def main():
    parser = argparse.ArgumentParser(description='反向 Shell 代理客户端')
    parser.add_argument('--server', '-s', required=True, help='云服务器 IP 或域名')
    parser.add_argument('--port', '-p', type=int, default=8888, help='服务器端口 (默认: 8888)')
    args = parser.parse_args()
    
    client = ReverseShellClient(
        server_host=args.server,
        server_port=args.port
    )
    
    try:
        asyncio.run(client.start())
    except KeyboardInterrupt:
        print("\n[*] 正在退出...")
        asyncio.run(client.disconnect())


if __name__ == '__main__':
    main()
