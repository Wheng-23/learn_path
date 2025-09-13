document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const formToggle = document.getElementById('form-toggle');
    const errorMessage = document.getElementById('error-message');

    // 切换逻辑保持不变
    formToggle.addEventListener('click', () => {
        if (loginForm.style.display === 'none') {
            loginForm.style.display = 'block';
            registerForm.style.display = 'none';
            formToggle.innerText = '还没有账号？点此注册';
        } else {
            loginForm.style.display = 'none';
            registerForm.style.display = 'block';
            formToggle.innerText = '已有账号？点此登录';
        }
        errorMessage.innerText = '';
    });

    // 【修改】注册逻辑绑定到表单的 "submit" 事件
    registerForm.addEventListener('submit', async (event) => {
        // 【关键】阻止表单的默认提交行为
        event.preventDefault();

        const username = document.getElementById('register-username').value;
        const password = document.getElementById('register-password').value;
        if (!username || !password) {
            errorMessage.innerText = '用户名和密码不能为空！';
            return;
        }

        const response = await fetch('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();
        if (response.ok) {
            alert('注册成功！请登录。');
            window.location.reload();
        } else {
            errorMessage.innerText = data.detail || '注册失败。';
        }
    });

    // 【修改】登录逻辑绑定到表单的 "submit" 事件
    loginForm.addEventListener('submit', async (event) => {
        // 【关键】阻止表单的默认提交行为，这样浏览器就不会错误跳转
        event.preventDefault();

        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;

        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch('/token', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });

        const data = await response.json();
        if (response.ok) {
            localStorage.setItem('accessToken', data.access_token);
            window.location.href = '/index.html';
        } else {
            errorMessage.innerText = data.detail || '用户名或密码错误。';
        }
    });
});