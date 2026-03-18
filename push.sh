#!/bin/bash
# 推送到 GitHub 脚本

set -e

echo "================================"
echo "Reverse Shell Proxy - GitHub Push"
echo "================================"
echo ""

# 检查 GitHub CLI
if ! command -v gh &> /dev/null; then
    echo "[!] GitHub CLI (gh) not found"
    echo "[*] Installing..."
    
    # 尝试安装 gh
    if command -v apt &> /dev/null; then
        sudo apt update && sudo apt install -y gh
    elif command -v yum &> /dev/null; then
        sudo yum install -y gh
    else
        echo "[!] Please install GitHub CLI manually:"
        echo "    https://cli.github.com/"
        exit 1
    fi
fi

# 检查登录状态
echo "[*] Checking GitHub authentication..."
if ! gh auth status &> /dev/null; then
    echo "[!] Not logged in to GitHub"
    echo "[*] Please run: gh auth login"
    echo ""
    echo "Steps:"
    echo "  1. Run: gh auth login"
    echo "  2. Select: GitHub.com"
    echo "  3. Select: HTTPS"
    echo "  4. Select: Yes (authenticate Git)"
    echo "  5. Select: Login with web browser"
    echo "  6. Copy code to browser"
    echo ""
    gh auth login
fi

echo "[+] GitHub authentication OK"
echo ""

# 询问仓库类型
echo "Select repository visibility:"
echo "  1) Public"
echo "  2) Private"
read -p "Choice (1/2): " choice

if [ "$choice" = "2" ]; then
    VISIBILITY="--private"
    echo "[*] Creating PRIVATE repository..."
else
    VISIBILITY="--public"
    echo "[*] Creating PUBLIC repository..."
fi

# 创建仓库并推送
echo "[*] Creating GitHub repository..."
gh repo create reverse-shell-proxy $VISIBILITY --source=. --push

echo ""
echo "================================"
echo "[+] Successfully pushed to GitHub!"
echo "================================"
echo ""
echo "Repository URL:"
echo "  https://github.com/$(gh api user -q .login)/reverse-shell-proxy"
echo ""
echo "You can now:"
echo "  1. Visit the repository URL above"
echo "  2. Clone it anywhere: git clone https://github.com/$(gh api user -q .login)/reverse-shell-proxy.git"
echo "  3. Share it with others"
