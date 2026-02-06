#!/usr/bin/env python3
"""
OpenClaw Bot - Synology Chat to OpenClaw Bridge
一个轻量级的Python服务，用于连接Synology Chat机器人与OpenClaw AI助手
"""

import json
import os
import sys
import asyncio
import websockets
import threading
from flask import Flask, request, jsonify
import requests
import ssl
from urllib.parse import urlparse
from datetime import datetime
import logging
from typing import Dict, Any, Optional


class OpenClawBot:
    def __init__(self, config_path: str = "config.json"):
        """初始化OpenClaw机器人"""
        self.config = self.load_config(config_path)
        self.ws_connection = None
        self.ws_connected = False
        self.ws_ready = False
        self.message_callbacks = {}
        self.message_queue = []
        self.request_id_counter = 0
        self.request_id_to_idempotency_key = {}
        self.idempotency_key_to_request_id = {}
        self.request_accumulators = {}
        self.request_state = {}
        self.last_processed_timestamp = 0
        
        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # 创建Flask应用
        self.app = Flask(__name__)
        self.setup_routes()

    def load_config(self, config_path: str) -> Dict[str, Any]:
        """加载配置文件"""
        # 首先尝试从环境变量加载
        config = {
            "openclaw": {
                "websocket_url": os.getenv("OPENCLAW_WS_URL", "ws://127.0.0.1:18789"),
                "token": os.getenv("OPENCLAW_TOKEN", ""),
                "agent_id": os.getenv("OPENCLAW_AGENT_ID", "main")
            },
            "synology_chat": {
                "webhook_port": int(os.getenv("SYNOLOGY_CHAT_PORT", "8086")),
                "webhook_path": os.getenv("SYNOLOGY_CHAT_PATH", "/webhook"),
                "api_endpoint": os.getenv("SYNOLOGY_API_ENDPOINT", "https://127.0.0.1:5001/webapi/entry.cgi"),
                "token": os.getenv("SYNOLOGY_CHAT_TOKEN", "")
            },
            "server": {
                "host": os.getenv("SERVER_HOST", "0.0.0.0"),
                "port": int(os.getenv("SERVER_PORT", "8086")),
                "ssl_verify": os.getenv("SSL_VERIFY", "false").lower() == "true"
            }
        }
        
        # 如果配置文件存在，则从文件加载配置
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                file_config = json.load(f)
                # 合并配置，文件配置优先
                config = {**config, **file_config}
        
        # 验证必要配置
        if not config["openclaw"]["token"]:
            raise ValueError("OpenClaw token is required. Please set OPENCLAW_TOKEN environment variable or configure in config.json")
        
        if not config["synology_chat"]["token"]:
            raise ValueError("Synology Chat token is required. Please set SYNOLOGY_CHAT_TOKEN environment variable or configure in config.json")
        
        return config

    def setup_routes(self):
        """设置Flask路由"""
        @self.app.route('/')
        def home():
            return jsonify({
                "status": "ok",
                "service": "openclaw-bot-python",
                "version": "1.0.0"
            })

        @self.app.route('/health')
        def health():
            return jsonify({
                "status": "ok",
                "service": "openclaw-bot-python",
                "ws_connected": self.ws_connected,
                "ws_ready": self.ws_ready
            })

        @self.app.route(self.config["synology_chat"]["webhook_path"], methods=['POST'])
        def webhook():
            return self.handle_webhook()

    def handle_webhook(self):
        """处理来自Synology Chat的webhook请求"""
        try:
            # 获取POST数据
            form_data = request.form.to_dict()
            
            # 验证token
            if form_data.get('token') != self.config["synology_chat"]["token"]:
                return "Unauthorized", 401
            
            # 提取用户数据
            user_id = form_data.get('user_id')
            username = form_data.get('username', '未知用户')
            message_text = form_data.get('text', '')
            timestamp = int(form_data.get('timestamp', str(int(datetime.now().timestamp()))))
            
            # 避免处理重复消息
            if timestamp <= self.last_processed_timestamp:
                return "Duplicate message ignored", 200
            
            self.last_processed_timestamp = timestamp
            
            # 异步处理消息
            threading.Thread(
                target=lambda: asyncio.run(
                    self.handle_incoming_message({
                        "user_id": user_id,
                        "username": username,
                        "message_text": message_text,
                        "timestamp": timestamp,
                        "raw": form_data
                    })
                ),
                daemon=True
            ).start()
            
            return "Webhook received and processed", 200
            
        except Exception as e:
            self.logger.error(f"处理webhook请求时出错: {str(e)}")
            return "Error processing webhook", 500

    async def connect_to_openclaw(self):
        """连接到OpenClaw WebSocket"""
        self.logger.info(f"正在连接到OpenClaw WebSocket: {self.config['openclaw']['websocket_url']}")
        
        try:
            # 禁用SSL验证（如果配置中设置了）
            ssl_context = None
            if not self.config["server"]["ssl_verify"]:
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
            
            # 连接WebSocket
            self.ws_connection = await websockets.connect(
                self.config['openclaw']['websocket_url'],
                extra_headers={"User-Agent": "openclaw-bot/1.0.0"},
                ssl=ssl_context
            )
            
            self.ws_connected = True
            self.logger.info("WebSocket连接已建立")
            
            # 发送连接挑战
            await self.send_connect_challenge()
            
            # 监听消息
            await self.listen_for_messages()
            
        except Exception as e:
            self.logger.error(f"WebSocket连接失败: {str(e)}")
            self.ws_connected = False
            self.ws_ready = False
            
            # 5秒后尝试重连
            await asyncio.sleep(5)
            await self.connect_to_openclaw()

    async def send_connect_challenge(self):
        """发送连接挑战请求"""
        connect_request = {
            "type": "req",
            "id": self.generate_request_id('conn'),
            "method": "connect",
            "params": {
                "minProtocol": 3,
                "maxProtocol": 3,
                "client": {
                    "id": "openclaw-bot",
                    "version": "1.0.0",
                    "platform": "python",
                    "mode": "bot"
                },
                "role": "operator",
                "scopes": ["operator.read", "operator.write", "operator.admin"],
                "auth": {
                    "token": self.config["openclaw"]["token"]
                },
                "locale": "zh-CN",
                "userAgent": "openclaw-bot/1.0.0"
            }
        }
        
        await self.ws_connection.send(json.dumps(connect_request))

    async def listen_for_messages(self):
        """监听WebSocket消息"""
        try:
            async for message in self.ws_connection:
                try:
                    msg_data = json.loads(message)
                    
                    # 处理连接挑战响应
                    if msg_data.get("type") == "event" and msg_data.get("event") == "connect.challenge":
                        # 发送连接请求
                        connect_request = {
                            "type": "req",
                            "id": self.generate_request_id('conn'),
                            "method": "connect",
                            "params": {
                                "minProtocol": 3,
                                "maxProtocol": 3,
                                "client": {
                                    "id": "openclaw-bot",
                                    "version": "1.0.0",
                                    "platform": "python",
                                    "mode": "bot"
                                },
                                "role": "operator",
                                "scopes": ["operator.read", "operator.write", "operator.admin"],
                                "auth": {
                                    "token": self.config["openclaw"]["token"]
                                },
                                "locale": "zh-CN",
                                "userAgent": "openclaw-bot/1.0.0"
                            }
                        }
                        
                        await self.ws_connection.send(json.dumps(connect_request))
                        
                    elif msg_data.get("type") == "res":
                        # 处理响应消息
                        callback = self.message_callbacks.get(msg_data.get("id"))
                        if callback:
                            callback(msg_data)
                    
                    elif msg_data.get("type") == "event" and msg_data.get("event") == "agent.message":
                        # 处理流式消息
                        self.handle_streaming_message(msg_data)
                        
                except json.JSONDecodeError:
                    self.logger.error("无法解析JSON消息")
                except Exception as e:
                    self.logger.error(f"处理WebSocket消息时出错: {str(e)}")
        except websockets.exceptions.ConnectionClosed:
            self.logger.warning("WebSocket连接已关闭，尝试重连...")
            self.ws_connected = False
            self.ws_ready = False
            await self.connect_to_openclaw()

    def handle_streaming_message(self, message):
        """处理流式消息"""
        payload = message.get("payload", {})
        message_id = payload.get("messageId")
        text = payload.get("text", "")
        
        if not message_id or not text:
            return
        
        request_id = self.idempotency_key_to_request_id.get(message_id)
        if request_id and self.request_accumulators.get(request_id):
            current = self.request_accumulators.get(request_id, '')
            current += text
            self.request_accumulators[request_id] = current

    def generate_request_id(self, prefix: str = 'req') -> str:
        """生成唯一的请求ID"""
        request_id = f"{prefix}_{int(datetime.now().timestamp())}_{self.request_id_counter}"
        self.request_id_counter += 1
        return request_id

    async def send_to_openclaw(self, message: str, user_id: str) -> dict:
        """发送消息到OpenClaw并等待响应"""
        if not self.ws_ready:
            # 添加到队列等待连接
            future = asyncio.Future()
            self.message_queue.append({"message": message, "user_id": user_id, "future": future})
            return await future
        
        request_id = self.generate_request_id('msg')
        idempotency_key = self.generate_request_id('idem')
        
        # 建立映射关系
        self.request_id_to_idempotency_key[request_id] = idempotency_key
        self.idempotency_key_to_request_id[idempotency_key] = request_id
        self.request_accumulators[request_id] = ''
        
        # 初始化请求状态
        self.request_state[request_id] = {
            "sent": False,
            "payload_count": 0,
            "total_payloads": 0
        }
        
        request = {
            "type": "req",
            "id": request_id,
            "method": "agent",
            "params": {
                "message": message,
                "agentId": self.config["openclaw"]["agent_id"],
                "idempotencyKey": idempotency_key
            }
        }
        
        # 创建Future来等待响应
        future = asyncio.Future()
        
        def response_callback(data):
            state = self.request_state.get(request_id)
            if not state or state["sent"]:
                return
            
            if data.get("type") == "res" and data.get("ok") and data.get("payload", {}).get("result", {}).get("payloads"):
                payloads = data["payload"]["result"]["payloads"]
                state["total_payloads"] = len(payloads)
                
                # 逐个发送每个payload
                async def send_payloads():
                    for i, payload in enumerate(payloads):
                        if payload.get("text") and payload["text"].strip():
                            try:
                                await self.send_reply_to_user(user_id, payload["text"])
                                state["payload_count"] += 1
                                
                                # 稍微延迟，避免发送太快
                                if i < len(payloads) - 1:
                                    await asyncio.sleep(0.5)  # 500ms延迟
                            except Exception as err:
                                self.logger.error(f"发送payload {i+1}失败: {str(err)}")
                    
                    # 标记为已发送，防止重复
                    state["sent"] = True
                    self.request_state[request_id] = state
                    
                    self.cleanup_request(request_id)
                    future.set_result({"payloads_sent": state["payload_count"], "total": len(payloads)})
                
                asyncio.create_task(send_payloads())
            elif data.get("type") == "res" and data.get("payload", {}).get("status") == "accepted":
                # 继续等待
                pass
            else:
                # 处理其他情况
                self.cleanup_request(request_id)
                future.set_result({"error": "Unexpected response format"})
        
        self.message_callbacks[request_id] = response_callback
        
        # 发送请求
        await self.ws_connection.send(json.dumps(request))
        
        # 设置超时
        try:
            result = await asyncio.wait_for(future, timeout=300)  # 5分钟超时
            return result
        except asyncio.TimeoutError:
            self.cleanup_request(request_id)
            return {"error": "Request timeout"}

    def cleanup_request(self, request_id: str):
        """清理请求资源"""
        idempotency_key = self.request_id_to_idempotency_key.get(request_id)
        if idempotency_key:
            self.idempotency_key_to_request_id.pop(idempotency_key, None)
            self.request_id_to_idempotency_key.pop(request_id, None)
        
        self.request_accumulators.pop(request_id, None)
        self.request_state.pop(request_id, None)
        self.message_callbacks.pop(request_id, None)

    async def handle_incoming_message(self, msg_data: Dict[str, Any]):
        """处理接收到的消息"""
        try:
            await self.send_to_openclaw(msg_data["message_text"], msg_data["user_id"])
        except Exception as error:
            self.logger.error(f'处理消息时出错: {str(error)}')
            try:
                await self.send_reply_to_user(msg_data["user_id"], f'处理消息时出现错误: {str(error)}')
            except Exception as e:
                self.logger.error(f'发送错误消息也失败: {str(e)}')

    async def send_reply_to_user(self, user_id: str, message: str) -> dict:
        """发送回复到用户"""
        # 准备POST数据
        post_data = {
            'api': 'SYNO.Chat.External',
            'method': 'chatbot',
            'version': 2,
            'token': self.config["synology_chat"]["token"],
            'payload': json.dumps({
                'text': message,
                'user_ids': [int(user_id)]
            })
        }
        
        # 解析API端点URL
        parsed_url = urlparse(self.config["synology_chat"]["api_endpoint"])
        
        # 创建请求参数
        verify_ssl = self.config["server"]["ssl_verify"]
        
        try:
            response = requests.post(
                self.config["synology_chat"]["api_endpoint"],
                data=post_data,
                verify=verify_ssl
            )
            
            response_data = response.json()
            if response_data.get("success"):
                return {
                    "message_id": response_data.get("data", {}).get("succ", {}).get("user_id_post_map", {}).get(user_id),
                    "chat_id": user_id,
                    "success": True
                }
            else:
                error_msg = response_data.get("error", {}).get("errors", "Unknown error")
                raise Exception(f"API Error: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            raise Exception(f"请求失败: {str(e)}")
        except Exception as e:
            raise Exception(f"发送消息失败: {str(e)}")

    def run_web_server(self):
        """运行Web服务器"""
        host = self.config["server"]["host"]
        port = self.config["server"]["webhook_port"]
        
        self.logger.info(f"启动Webhook服务器，监听端口: {port}")
        self.logger.info(f"Webhook路径: {self.config['synology_chat']['webhook_path']}")
        
        # 运行Flask应用
        self.app.run(
            host=host,
            port=port,
            debug=False,
            use_reloader=False
        )

    async def run_websocket_client(self):
        """运行WebSocket客户端"""
        await self.connect_to_openclaw()

    def start(self):
        """启动服务"""
        self.logger.info("OpenClaw Bot服务启动中...")
        self.logger.info(f"OpenClaw WebSocket URL: {self.config['openclaw']['websocket_url']}")
        self.logger.info(f"Synology Chat端口: {self.config['synology_chat']['webhook_port']}")
        
        # 在后台线程中启动WebSocket连接
        def run_ws():
            asyncio.run(self.run_websocket_client())
        
        ws_thread = threading.Thread(target=run_ws, daemon=True)
        ws_thread.start()
        
        # 在主线程中运行Web服务器
        self.run_web_server()


def main():
    """主函数"""
    config_path = os.getenv("CONFIG_PATH", "config.json")
    
    try:
        bot = OpenClawBot(config_path)
        bot.start()
    except KeyboardInterrupt:
        print("\n正在关闭OpenClaw Bot服务...")
        sys.exit(0)
    except Exception as e:
        print(f"服务启动失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()