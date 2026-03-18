# 推送到 GitHub 指南

## 方法1: 使用 GitHub CLI (推荐)

### 1. 登录 GitHub

```bash
gh auth login
```

按照提示选择：
- What account do you want to log into? **GitHub.com**
- What is your preferred protocol for Git operations? **HTTPS**
- Authenticate Git with your GitHub credentials? **Yes**
- How would you like to authenticate? **Login with a web browser**

复制提供的验证码到浏览器完成登录。

### 2. 创建仓库并推送

```bash
# 创建私有仓库
gh repo create reverse-shell-proxy --private --source=. --push

# 或创建公开仓库
gh repo create reverse-shell-proxy --public --source=. --push
```

## 方法2: 手动推送

### 1. 在 GitHub 上创建仓库

1. 访问 https://github.com/new
2. 输入仓库名: `reverse-shell-proxy`
3. 选择 Public 或 Private
4. 点击 **Create repository**

### 2. 添加远程仓库并推送

```bash
# 添加远程仓库（替换 YOUR_USERNAME 为你的 GitHub 用户名）
git remote add origin https://github.com/YOUR_USERNAME/reverse-shell-proxy.git

# 推送代码
git branch -M main
git push -u origin main
```

## 方法3: 使用 SSH 密钥

### 1. 生成 SSH 密钥（如果没有）

```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
cat ~/.ssh/id_ed25519.pub
```

### 2. 添加 SSH 密钥到 GitHub

1. 访问 https://github.com/settings/keys
2. 点击 **New SSH key**
3. 粘贴公钥内容

### 3. 使用 SSH 推送

```bash
git remote add origin git@github.com:YOUR_USERNAME/reverse-shell-proxy.git
git branch -M main
git push -u origin main
```

## 验证推送

推送完成后，访问:
```
https://github.com/YOUR_USERNAME/reverse-shell-proxy
```

## 当前仓库状态

```bash
cd /home/admin/.openclaw/workspace/reverse-shell-proxy
git log --oneline
```

当前提交历史：
- `b8989a1` Add MIT License
- `32739cc` Add GitHub Actions CI workflow
- `44e3e77` Add .gitignore
- `06ead86` Initial commit: Reverse Shell Proxy
