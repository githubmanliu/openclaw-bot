# OpenClaw Bot - Synology Chat to OpenClaw Bridge

一个轻量级的Python服务，用于连接Synology Chat机器人与OpenClaw AI助手，实现消息转发和流式响应功能。

In certain environments where Telegram cannot be used, and you don't want to use various chat applications monitored by big companies, I decided to use Synology Chat. Testing revealed that the inability to send files is a limitation on Synology's side, but with NAS and OpenClaw, why send files? You can simply use a shared folder on NAS with OpenClaw. Once you solve the external network access for the chat, you can use OpenClaw from outside the network. Everything becomes so secure......

## 功能特性 / Features

- 接收来自Synology Chat的消息 / Receive messages from Synology Chat
- 通过WebSocket连接到OpenClaw / Connect to OpenClaw via WebSocket
- 将消息转发给OpenClaw处理 / Forward messages to OpenClaw for processing
- 将OpenClaw的流式响应转发回Synology Chat / Forward OpenClaw's streaming responses back to Synology Chat
- 支持多用户和并发处理 / Support multi-users and concurrent processing
- 配置化部署 / Configurable deployment

## 系统要求 / System Requirements

- Python 3.8+
- pip包管理器 / pip package manager

## 安装与部署 / Installation and Deployment

### 1. 下载项目 / Download Project

```bash
git clone <repository-url>
cd openclaw-bot
```

### 2. 安装依赖 / Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. 配置服务 / Configure Service

创建配置文件 `config.json`，参考 `config.example.json`：
Create configuration file `config.json`, refer to `config.example.json`:

```json
{
  "openclaw": {
    "websocket_url": "ws://127.0.0.1:18789",
    "token": "your_openclaw_token_here",
    "agent_id": "main"
  },
  "synology_chat": {
    "webhook_port": 8086,
    "webhook_path": "/webhook",
    "api_endpoint": "https://your-nas-ip:5001/webapi/entry.cgi",
    "token": "your_synology_chat_token_here"
  }
}
```

## 配置获取指南 / Configuration Guide

### OpenClaw配置获取方法 / OpenClaw Configuration Method

1. **WebSocket URL**: 
   - 默认为 `ws://127.0.0.1:18789` / Default is `ws://127.0.0.1:18789`
   - 检查OpenClaw网关配置，确认WebSocket端口 / Check OpenClaw gateway configuration to confirm WebSocket port

2. **OpenClaw Token**:
   最简单直接问你的openclaw，"我要用api调用你，给我你的密令"
   The simplest way is to directly ask your OpenClaw: "I want to call you via API, give me your token"
   - 在OpenClaw配置文件 `~/.openclaw/openclaw.json` 中查找 / Look up in OpenClaw config file `~/.openclaw/openclaw.json`
   - 查找 `gateway.auth.token` 字段的值 / Find the value of `gateway.auth.token` field
   - 示例位置: `~/.openclaw/openclaw.json` / Example location: `~/.openclaw/openclaw.json`

3. **Agent ID**:
   - 通常是 `main` 或您配置的主代理ID（我没有特别设置就是默认） / Usually `main` or your configured main agent ID (default if no special setting)
   - 可通过 `openclaw agents list` 命令查看 / Can be viewed via `openclaw agents list` command

### Synology Chat配置获取方法 / Synology Chat Configuration Method

1. **API Endpoint**:
   - 格式: `https://[YOUR_NAS_IP]:5001/webapi/entry.cgi` / Format: `https://[YOUR_NAS_IP]:5001/webapi/entry.cgi`
   - 替换 `[YOUR_NAS_IP]` 为您的Synology NAS的内网IP地址 / Replace `[YOUR_NAS_IP]` with your Synology NAS's internal IP address

2. **Synology Chat Token**:
   - 管理员登录Synology DSM，给openclaw创建一个账号密码，权限开一个文件夹（用来跟openclaw共享文件）和file station，还有chat就行。
   - Administrator logs into Synology DSM, creates an account password for openclaw, grants permissions for a folder (for sharing files with openclaw), File Station, and Chat.
   - 主账号进入Chat应用，注意不是server.点击右上角自己的头像选择整合，然后选机器人 创建机器人。
   - Main account enters Chat application, note it's not server. Click upper right corner on your avatar, select Integration, then select Bot to create a robot.
   - 你获取到 传入url------xxxxxxxxxx.和令牌。（这是chat给你的它的通讯地址和钥匙。有了这个你才能给他发信息。）
   - You get the incoming url------xxxxxxxxxx. and token. (This is the communication address and key given by Chat. With this, you can send messages to it.)
   - 传出url是需要我们填写的，就是告诉chat怎么给你发信息，发到哪里（怎么填写看下面）
   - Outgoing URL is what we need to fill in, telling Chat how to send messages to you and where (see below for how to fill)

3. **Webhook Port**:
   - 目前设置的端口————服务监听的端口，默认为 `8086`（你可以改），这时候你的传出url就是 'http://（你的openclaw的内网ip）:8086/webhook'
   - Currently set port - service listening port, default is `8086` (you can change), at this time your outgoing URL is 'http://(your openclaw's internal ip):8086/webhook'
   - 确保该端口未被其他服务占用 / Ensure this port is not occupied by other services

## 启动服务 / Start Service

```bash
python openclaw_bot.py
```

## Docker部署（可选） / Docker Deployment (Optional)

如果需要Docker部署，可以使用以下命令：
If Docker deployment is needed, use the following commands:

```bash
docker build -t openclaw-bot .
docker run -d -p 8086:8086 -v $(pwd)/config.json:/app/config.json openclaw-bot
```

## 环境变量配置（替代config.json） / Environment Variable Configuration (Alternative to config.json)

您也可以使用环境变量来配置服务：
You can also configure the service using environment variables:

```bash
export OPENCLAW_WS_URL="ws://127.0.0.1:18789"
export OPENCLAW_TOKEN="your_token_here"
export OPENCLAW_AGENT_ID="main"
export SYNOLGY_CHAT_PORT=8086
export SYNOLGY_CHAT_TOKEN="your_synology_token"
export SYNOLGY_API_ENDPOINT="https://your-nas-ip:5001/webapi/entry.cgi"
```

## 项目结构 / Project Structure

```
openclaw-bot/
├── openclaw_bot.py          # 主服务文件 / Main service file
├── config.example.json       # 配置示例 / Configuration example
├── requirements.txt          # Python依赖 / Python dependencies
├── README.md                 # 项目说明 / Project description
├── Dockerfile                # Docker构建文件（可选） / Docker build file (optional)
└── docker-compose.yml        # Docker Compose配置（可选） / Docker Compose configuration (optional)
```

## 故障排除 / Troubleshooting

### 常见问题 / Common Issues

1. **连接失败 / Connection Failure**:
   - 检查OpenClaw服务是否运行 / Check if OpenClaw service is running
   - 确认WebSocket URL和Token正确 / Confirm WebSocket URL and Token are correct

2. **Synology Chat无法连接 / Synology Chat Cannot Connect**:
   - 检查NAS防火墙设置 / Check NAS firewall settings
   - 确认端口8086（或自定义端口）开放 / Confirm port 8086 (or custom port) is open

3. **SSL证书错误 / SSL Certificate Error**:
   - 如果使用自签名证书，可能需要禁用SSL验证（仅开发环境） / If using self-signed certificates, may need to disable SSL verification (development environment only)

### 日志查看 / Log Viewing

服务运行时会输出详细的日志信息，有助于排查问题。
Detailed log information is output during service operation, which helps troubleshoot issues.

## 许可证 / License

MIT License