# OpenClaw Bot 部署指南

## 环境要求

- Python 3.8+
- pip包管理器
- 访问OpenClaw服务的权限
- 访问Synology NAS的权限

## 配置详解

### OpenClaw配置项

1. **websocket_url**: OpenClaw网关的WebSocket地址
   - 默认: `ws://127.0.0.1:18789`
   - 请确保OpenClaw服务正在运行

2. **token**: OpenClaw认证令牌
   - 位置: `~/.openclaw/openclaw.json` 中的 `gateway.auth.token`
   - 用于身份验证

3. **agent_id**: 要使用的代理ID
   - 默认: `main`
   - 可通过 `openclaw agents list` 查看

### Synology Chat配置项

1. **webhook_port**: 服务监听端口
   - 默认: `8086`
   - 确保端口未被占用

2. **api_endpoint**: Synology Chat API地址
   - 格式: `https://[YOUR_NAS_IP]:5001/webapi/entry.cgi`
   - 替换为您的NAS实际IP地址

3. **token**: Synology Chat机器人令牌
   - 在Synology DSM的Chat应用中创建机器人时获得

### 服务器配置项

1. **host**: 服务绑定的主机地址
   - 默认: `0.0.0.0` (允许所有IP访问)

2. **ssl_verify**: SSL证书验证
   - 默认: `false` (适用于自签名证书)
   - 生产环境建议设为 `true`

## 部署方式

### 方式一：本地部署

1. 克隆或下载项目
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 复制配置文件：
   ```bash
   cp config.example.json config.json
   ```
4. 编辑 `config.json`，填入正确的配置
5. 启动服务：
   ```bash
   python openclaw_bot.py
   ```

### 方式二：使用启动脚本

```bash
./run.sh
```

### 方式三：Docker部署

1. 构建并启动：
   ```bash
   docker-compose up -d
   ```

2. 查看日志：
   ```bash
   docker-compose logs -f
   ```

## 环境变量配置

您也可以使用环境变量覆盖配置文件中的设置：

```bash
export OPENCLAW_WS_URL="ws://127.0.0.1:18789"
export OPENCLAW_TOKEN="your_openclaw_token"
export OPENCLAW_AGENT_ID="main"
export SYNOLOGY_CHAT_PORT=8086
export SYNOLOGY_CHAT_TOKEN="your_synology_token"
export SYNOLOGY_API_ENDPOINT="https://your-nas-ip:5001/webapi/entry.cgi"
export SERVER_HOST="0.0.0.0"
export SERVER_PORT=8086
export SSL_VERIFY=false
```

## 服务管理

### 启动服务
```bash
python openclaw_bot.py
```

### 停止服务
使用 Ctrl+C 停止服务

### 作为系统服务运行

您可以将此服务配置为系统服务，以便在系统启动时自动运行。

## 故障排除

### 连接问题
- 检查OpenClaw服务是否运行
- 确认WebSocket URL和Token正确
- 检查防火墙设置

### Synology Chat问题
- 确认Synology NAS网络可达
- 检查Synology Chat服务是否启用
- 验证机器人令牌是否正确

### 日志分析
服务运行时会输出详细日志，有助于排查问题。

## 安全注意事项

1. 妥善保管配置文件中的敏感信息（tokens）
2. 在生产环境中启用SSL验证
3. 使用专用用户运行服务
4. 定期更新依赖包