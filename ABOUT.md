# OpenClaw Bot 项目说明

## 项目概述

OpenClaw Bot是一个轻量级的Python服务，用于连接Synology Chat机器人与OpenClaw AI助手，实现消息转发和流式响应功能。

## 项目历史

此项目最初命名为"xiaoxigua-bot"，为小西瓜AI助手定制开发。后来为了通用化，将项目名称改为"openclaw_bot"，使其可以适用于任何OpenClaw用户。

## 核心功能

- 接收来自Synology Chat的消息
- 通过WebSocket连接到OpenClaw
- 将消息转发给OpenClaw处理
- 将OpenClaw的流式响应转发回Synology Chat
- 支持多用户和并发处理
- 配置化部署

## 文件结构

```
openclaw_bot/
├── openclaw_bot.py          # 主服务文件
├── config.example.json      # 配置示例
├── requirements.txt         # Python依赖
├── README.md                # 项目说明
├── DEPLOYMENT_GUIDE.md      # 部署指南
├── ABOUT.md                 # 项目说明
├── LICENSE                  # 许可证
├── run.sh                   # 启动脚本
├── Dockerfile               # Docker构建文件
└── docker-compose.yml       # Docker Compose配置
```