#!/bin/bash

# XiaoXiGua Bot 启动脚本

echo "=== XiaoXiGua Bot 启动脚本 ==="

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python3"
    exit 1
fi

# 检查配置文件是否存在
if [ ! -f "config.json" ]; then
    echo "警告: config.json 不存在，使用示例配置文件创建..."
    if [ -f "config.example.json" ]; then
        cp config.example.json config.json
        echo "已复制示例配置文件，请修改 config.json 中的配置后再启动服务"
        echo "请特别注意设置OpenClaw token和Synology Chat token"
        exit 1
    else
        echo "错误: 找不到配置文件模板"
        exit 1
    fi
fi

# 检查依赖
if [ ! -f "requirements.txt" ]; then
    echo "错误: 找不到requirements.txt文件"
    exit 1
fi

echo "安装依赖包..."
pip3 install -r requirements.txt

echo "启动 OpenClaw Bot 服务..."
python3 openclaw_bot.py