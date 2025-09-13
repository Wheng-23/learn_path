document.addEventListener("DOMContentLoaded", () => {
    // 1. 登录状态检查
    // 【修改 1】使用正确的 localStorage 键名 'accessToken'
    const token = localStorage.getItem('accessToken');
    if (!token) {
        // 【修改 2】跳转到正确的登录页面 '/login.html'
        window.location.href = '/login.html';
        return;
    }

    // 2. 获取所有需要的页面元素
    const chatBox = document.getElementById('chat-box');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const typingIndicator = document.getElementById('typing-indicator');

    // 3. 定义消息添加函数
    function addMessage(text, sender) {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message', `${sender}-message`);
        const p = document.createElement('p');
        p.innerHTML = text.replace(/\n/g, '<br>'); // 支持换行显示
        messageElement.appendChild(p);
        chatBox.appendChild(messageElement);
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // 4. 定义核心的发送消息函数
    async function sendMessage() {
        const message = userInput.value.trim();
        if (!message || sendBtn.disabled) return;

        addMessage(message, 'user');
        userInput.value = '';
        sendBtn.disabled = true;
        sendBtn.innerText = '正在思考...';
        typingIndicator.style.display = 'flex';
        chatBox.scrollTop = chatBox.scrollHeight;

        try {
            // 【修改 1】使用正确的 localStorage 键名 'accessToken'
            const currentToken = localStorage.getItem('accessToken');
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${currentToken}` },
                body: JSON.stringify({ message: message })
            });

            if (response.status === 401) {
                alert('登录已过期，请重新登录。');
                // 【修改 1】使用正确的 localStorage 键名 'accessToken'
                localStorage.removeItem('accessToken');
                // 【修改 2】跳转到正确的登录页面 '/login.html'
                window.location.href = '/login.html';
                return;
            }

            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail || `HTTP error! status: ${response.status}`);
            }
            addMessage(data.reply, 'bot');
        } catch (error) {
            console.error('Error:', error);
            addMessage(`抱歉，与服务器通信时发生错误: ${error.message}`, 'bot');
        } finally {
            sendBtn.disabled = false;
            sendBtn.innerText = '发送';
            typingIndicator.style.display = 'none';
        }
    }

    // 5. 绑定事件监听器
    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            sendMessage();
        }
    });

    // 定义并调用欢迎语函数
    function showWelcomeMessage() {
        if (chatBox.children.length === 0) {
             addMessage('你好！我是您的通信原理AI导师。您可以随时向我请求学习路径，或直接提出问题。', 'bot');
        }
    }

    // 6. 在最后调用欢迎语函数
    showWelcomeMessage();
});