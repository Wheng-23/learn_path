document.addEventListener('DOMContentLoaded', () => {
    // 1. 检查登录状态
    const token = localStorage.getItem('accessToken');
    if (!token) {
        window.location.href = '/login.html';
        return;
    }

    // 2. 获取并渲染画像数据
    async function fetchProfileData() {
        try {
            const response = await fetch('/profile_data', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
             if (response.status === 401) {
                alert('登录已过期，请重新登录。');
                window.location.href = '/login.html';
                return;
            }
            const data = await response.json();

            if (data.message) {
                document.getElementById('username-display').textContent = '学习者画像';
                document.getElementById('stats-container').innerHTML = `<p>${data.message}</p>`;
                return;
            }

            // 渲染页面内容
            renderProfile(data);

        } catch (error) {
            console.error('获取画像数据失败:', error);
            document.getElementById('stats-container').innerHTML = `<p>加载数据失败，请稍后再试。</p>`;
        }
    }

    function renderProfile(data) {
        // 渲染标题和统计信息
        document.getElementById('username-display').textContent = `${data.username} 的学习者画像`;
        const statsContainer = document.getElementById('stats-container');
        statsContainer.innerHTML = `
            <div class="stat-item"><span>平均掌握度</span><span>${data.overall_score} / 1</span></div>
            <div class="stat-item"><span>已测知识点数</span><span>${data.total_tested_points}</span></div>
        `;

        // 渲染强项和弱项列表
        const strengthsList = document.getElementById('strengths-list');
        strengthsList.innerHTML = data.strengths.map(item => `
            <div class="knowledge-item strength">
                <span>${item.knowledge_point}</span>
                <span>${item.score.toFixed(2)}</span>
            </div>
        `).join('');

        const weaknessesList = document.getElementById('weaknesses-list');
        weaknessesList.innerHTML = data.weaknesses.map(item => `
            <div class="knowledge-item weakness">
                <span>${item.knowledge_point}</span>
                <span>${item.score.toFixed(2)}</span>
            </div>
        `).join('');

        // 渲染图表
        renderMasteryChart(data.mastery_details);
    }

    function renderMasteryChart(details) {
        const ctx = document.getElementById('masteryChart').getContext('2d');

        const labels = details.map(item => item.knowledge_point);
        const scores = details.map(item => item.score);

        // 根据分数决定颜色
        const backgroundColors = scores.map(score => {
            if (score >= 8) return 'rgba(40, 167, 69, 0.7)'; // 优秀 (绿色)
            if (score >= 6) return 'rgba(0, 123, 255, 0.7)'; // 良好 (蓝色)
            if (score >= 4) return 'rgba(255, 193, 7, 0.7)';  // 一般 (黄色)
            return 'rgba(220, 53, 69, 0.7)'; // 较弱 (红色)
        });

        new Chart(ctx, {
            type: 'bar', // 条形图
            data: {
                labels: labels,
                datasets: [{
                    label: '掌握度分数',
                    data: scores,
                    backgroundColor: backgroundColors,
                    borderColor: backgroundColors.map(color => color.replace('0.7', '1')),
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                indexAxis: 'y', // 让条形图横向显示，更适合长标签
                scales: {
                    x: {
                        beginAtZero: true,
                        max: 1 // 分数最大值为1
                    }
                },
                plugins: {
                    legend: {
                        display: false // 数据集只有一个，可以隐藏图例
                    }
                }
            }
        });
    }

    // 3. 执行
    fetchProfileData();
});