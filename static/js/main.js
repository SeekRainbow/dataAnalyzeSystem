// 智能瞭望数据分析处理系统 - 前端交互脚本（优化版）

// 实用工具函数
const utils = {
    // 防抖函数
    debounce: (func, wait) => {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    // 节流函数
    throttle: (func, limit) => {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }
};

// 通知消息管理
class NotificationManager {
    constructor() {
        this.container = null;
        this.init();
    }
    
    init() {
        this.container = document.createElement('div');
        this.container.className = 'notifications';
        document.body.appendChild(this.container);
    }
    
    show(message, type = 'info', duration = 3000) {
        // 限制同时显示的通知数量
        if (this.container.children.length > 5) {
            this.container.removeChild(this.container.firstChild);
        }
        
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        notification.style.opacity = '0';
        notification.style.transform = 'translateX(100%)';
        notification.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
        
        this.container.appendChild(notification);
        
        // 触发重排后显示动画
        requestAnimationFrame(() => {
            notification.style.opacity = '1';
            notification.style.transform = 'translateX(0)';
        });
        
        // 自动关闭
        setTimeout(() => {
            notification.style.opacity = '0';
            notification.style.transform = 'translateX(100%)';
            
            setTimeout(() => {
                // 检查元素是否仍然存在
                if (this.container.contains(notification)) {
                    this.container.removeChild(notification);
                }
            }, 300);
        }, duration);
    }
    
    success(message) {
        this.show(message, 'success');
    }
    
    error(message) {
        this.show(message, 'error');
    }
    
    warning(message) {
        this.show(message, 'warning');
    }
    
    info(message) {
        this.show(message, 'info');
    }
}

// 创建通知管理器实例
const notifications = new NotificationManager();

// 加载状态管理器
class LoadingManager {
    constructor() {
        this.loadingElements = new Map();
    }
    
    show(containerId, text = '加载中...') {
        const container = document.getElementById(containerId);
        if (!container) return;
        
        // 保存原始内容
        this.loadingElements.set(containerId, container.innerHTML);
        
        // 使用模板字符串创建加载内容
        const loadingHTML = `
            <div class="loading-container">
                <div class="loading-spinner"></div>
                <span class="loading-text">${text}</span>
            </div>
        `;
        
        // 一次性设置HTML，减少DOM操作
        container.innerHTML = loadingHTML;
    }
    
    hide(containerId) {
        const container = document.getElementById(containerId);
        if (!container || !this.loadingElements.has(containerId)) return;
        
        // 恢复原始内容
        container.innerHTML = this.loadingElements.get(containerId);
        this.loadingElements.delete(containerId);
    }
}

// 创建加载状态管理器实例
const loadingManager = new LoadingManager();

// 搜索功能
async function performSearch() {
    const keywordInput = document.getElementById('search-keyword');
    const resultsContainer = document.getElementById('search-results');
    const searchButton = document.getElementById('search-button');
    const keyword = keywordInput.value.trim();
    
    if (!keyword) {
        notifications.error('请输入搜索关键词');
        return;
    }
    
    // 显示加载状态
    loadingManager.show('search-results', `正在搜索关键词 "${keyword}"...`);
    searchButton.disabled = true;
    
    try {
        // 获取选定的搜索引擎
        const engineSelect = document.getElementById('search-engine');
        const engine = engineSelect ? engineSelect.value : 'baidu';
        
        // 发送搜索请求
        const response = await fetch('/api/search', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ keyword: keyword, engine: engine })
        });
        
        // 检查响应状态
        if (!response.ok) {
            throw new Error(`服务器错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            // 显示搜索结果
            displaySearchResults(data.data, keyword);
            notifications.success(data.message);
        } else {
            throw new Error(data.message);
        }
    } catch (error) {
        notifications.error(error.message || '搜索失败，请稍后重试');
        // 显示空状态
        resultsContainer.innerHTML = `
            <div class="empty-state">
                <h3>搜索失败</h3>
                <p>${error.message || '无法获取搜索结果，请稍后重试'}</p>
            </div>
        `;
    } finally {
        // 使用setTimeout确保UI更新流畅
        setTimeout(() => {
            searchButton.disabled = false;
        }, 100);
    }
}

// 防抖版本的搜索函数
const debouncedSearch = utils.debounce(performSearch, 300);

// 显示搜索结果
function displaySearchResults(results, keyword) {
    const resultsContainer = document.getElementById('search-results');
    const resultsHeader = document.getElementById('results-header');
    
    // 保存当前搜索的关键词和结果（使用闭包而不是全局变量）
    const searchContext = {
        keyword,
        results
    };
    
    // 缓存DOM引用以减少查询
    resultsHeader.innerHTML = `
        <div class="results-header">
            <h3>搜索结果："${keyword}" (找到 ${results.length} 条)</h3>
            <div class="save-buttons">
                <button id="save-selected-btn" class="save-btn save-selected-btn">
                    保存选中结果
                </button>
                <button id="save-all-btn" class="save-btn save-all-btn">
                    保存全部结果
                </button>
            </div>
        </div>
    `;
    
    // 添加保存选中结果按钮的事件监听
    document.getElementById('save-selected-btn').addEventListener('click', function handler() {
        saveSelectedResults(null, searchContext.keyword);
        // 移除监听器避免内存泄漏
        this.removeEventListener('click', handler);
    });
    
    // 添加保存按钮的事件监听 - 支持保存选中结果
    document.getElementById('save-all-btn').addEventListener('click', function handler() {
        // 根据按钮文本决定是保存全部还是只保存选中
        const button = this;
        if (button.textContent.trim() === '保存全部结果') {
            // 保存全部结果
            saveSelectedResults(searchContext.results, searchContext.keyword);
        } else {
            // 只保存选中的结果
            saveSelectedResults(null, searchContext.keyword);
        }
        // 移除监听器避免内存泄漏
        this.removeEventListener('click', handler);
    });
    
    // 生成结果列表
    if (results.length === 0) {
        resultsContainer.innerHTML = `
            <div class="empty-state">
                <h3>未找到结果</h3>
                <p>没有找到与 "${keyword}" 相关的搜索结果</p>
            </div>
        `;
        return;
    }
    
    // 使用文档片段减少重排
    const fragment = document.createDocumentFragment();
    const resultsGrid = document.createElement('div');
    resultsGrid.className = 'results-grid';
    
    // 一次性生成HTML并设置
    const resultsHtml = results.map((result, index) => `
        <div class="result-card" data-index="${index}">
            <input type="checkbox" class="result-checkbox" data-index="${index}">
            <div class="result-cover">
                <div class="result-cover-container">
                    ${result.cover_url ? 
                        `<img src="${result.cover_url}" alt="${result.title}" loading="lazy" onerror="this.onerror=null;this.parentElement.innerHTML='<svg width=\"100%\" height=\"100%\" viewBox=\"0 0 24 24\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\"><rect width=\"24\" height=\"24\" rx=\"2\" fill=\"#f0f0f0\"/><path d=\"M19 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 14H5V6h14v12zM10 9l2 3 3-4 4 5H7l3-4z\" fill=\"#999\"/></svg>';">` : 
                        '<svg width="100%" height="100%" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><rect width="24" height="24" rx="2" fill="#f0f0f0"/><path d="M19 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 14H5V6h14v12zM10 9l2 3 3-4 4 5H7l3-4z" fill="#999"/></svg>'
                    }
                </div>
            </div>
            <div class="result-content">
                <div class="result-header">
                    <h4 class="result-title">${result.title}</h4>
                    <span class="result-source">${result.source || result.engine || '未知来源'}</span>
                </div>
                <p class="result-abstract">${result.abstract}</p>
                <a href="${result.link}" class="result-link" target="_blank" rel="noopener">查看详情</a>
            </div>
        </div>
    `).join('');
    
    resultsGrid.innerHTML = resultsHtml;
    fragment.appendChild(resultsGrid);
    
    // 清空并添加新内容
    resultsContainer.innerHTML = '';
    resultsContainer.appendChild(fragment);
    
    // 批量添加事件监听器，使用事件委托优化
    resultsContainer.addEventListener('change', (e) => {
        if (e.target.classList.contains('result-checkbox')) {
            const index = e.target.dataset.index;
            const card = resultsContainer.querySelector(`.result-card[data-index="${index}"]`);
            if (e.target.checked) {
                card.classList.add('selected');
            } else {
                card.classList.remove('selected');
            }
        }
    });
}

// 保存选定的结果
async function saveSelectedResults(results = null, keyword = null) {
    // 如果没有传入结果，获取选中的结果
    let selectedResults = results;
    let currentKeyword = keyword;
    
    // 如果没有传入关键词，尝试从当前搜索上下文中获取
    if (!currentKeyword) {
        const resultsHeader = document.querySelector('.results-header h3');
        if (resultsHeader) {
            // 从结果标题中提取关键词（例如："搜索结果："关键词" (找到 10 条)"）
            const keywordMatch = resultsHeader.textContent.match(/搜索结果："([^"]+)"/);
            if (keywordMatch && keywordMatch[1]) {
                currentKeyword = keywordMatch[1];
            }
        }
    }
    
    if (!selectedResults) {
        // 使用闭包而不是全局变量
        const resultsContainer = document.getElementById('search-results');
        selectedResults = [];
        
        // 使用querySelectorAll一次性获取所有选中的复选框
        const checkboxes = resultsContainer.querySelectorAll('.result-checkbox:checked');
        
        // 优化性能，避免在循环中进行DOM操作
        for (let i = 0; i < checkboxes.length; i++) {
            const checkbox = checkboxes[i];
            const index = parseInt(checkbox.dataset.index);
            // 可以从元素的data属性中获取结果数据
            const resultCard = checkbox.closest('.result-card');
            if (resultCard) {
                // 从DOM中提取数据或使用缓存
                selectedResults.push({
                    title: resultCard.querySelector('.result-title').textContent,
                    link: resultCard.querySelector('.result-link').href,
                    abstract: resultCard.querySelector('.result-abstract').textContent,
                    cover_url: resultCard.querySelector('img')?.src || '',
                    source: resultCard.querySelector('.result-source').textContent,
                    engine: resultCard.querySelector('.result-source').textContent
                });
            }
        }
        
        if (selectedResults.length === 0) {
            notifications.warning('请先选择要保存的结果');
            return;
        }
    }
    
    // 显示加载状态
    loadingManager.show('search-results', '正在保存结果...');
    
    try {
        // 发送保存请求
        const response = await fetch('/api/save_results', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                keyword: currentKeyword,
                results: selectedResults
            })
        });
        
        // 检查响应状态
        if (!response.ok) {
            throw new Error(`服务器错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            notifications.success(data.message);
            // 清空选中状态 - 优化版本
            const resultsContainer = document.getElementById('search-results');
            const selectedCards = resultsContainer.querySelectorAll('.result-card.selected');
            
            // 使用requestAnimationFrame优化视觉效果
            requestAnimationFrame(() => {
                selectedCards.forEach(card => {
                    const checkbox = card.querySelector('.result-checkbox');
                    checkbox.checked = false;
                    card.classList.remove('selected');
                });
            });
        } else {
            throw new Error(data.message);
        }
    } catch (error) {
        notifications.error(error.message || '保存失败，请稍后重试');
    } finally {
        // 隐藏加载状态
        loadingManager.hide('search-results');
    }
}

// 数据仓库功能 - 使用闭包保存状态
const repositoryModule = (() => {
    // 私有状态
    let currentPage = 1;
    let currentKeyword = '';
    let currentDate = '';
    let isLoading = false;
    
    // 防抖加载函数
    const debouncedLoad = utils.debounce(async (page = 1, keyword = '', date = '') => {
        // 防止重复加载
        if (isLoading) return;
        isLoading = true;
        
        const dataContainer = document.getElementById('repository-data');
        
        // 更新当前参数
        currentPage = page;
        if (keyword !== undefined) currentKeyword = keyword;
        if (date !== undefined) currentDate = date;
        
        // 显示加载状态
        loadingManager.show('repository-data', '正在加载数据...');
        
        try {
            // 构建查询参数
            const params = new URLSearchParams();
            params.append('page', page);
            params.append('per_page', 20);
            if (keyword) params.append('keyword', keyword);
            if (date) params.append('date', date);
            
            // 发送请求
            const response = await fetch(`/api/data_repository?${params.toString()}`);
            
            // 检查响应状态
            if (!response.ok) {
                throw new Error(`服务器错误: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                // 更新日期选择器
                updateDateFilter(data.dates);
                
                // 显示数据
                displayRepositoryData(data.data, data.pagination);
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            notifications.error(error.message || '加载数据失败，请稍后重试');
            // 显示空状态
            dataContainer.innerHTML = `
                <div class="empty-state">
                    <h3>加载失败</h3>
                    <p>${error.message || '无法加载数据，请稍后重试'}</p>
                </div>
            `;
        } finally {
            // 隐藏加载状态
            loadingManager.hide('repository-data');
            isLoading = false;
        }
    }, 200);
    
    // 获取当前状态的公共方法
    const getState = () => ({
        currentPage,
        currentKeyword,
        currentDate
    });
    
    return {
        load: debouncedLoad,
        getState
    };
})();

// 对外暴露的加载函数
async function loadRepositoryData(page = 1, keyword = '', date = '') {
    return repositoryModule.load(page, keyword, date);
}

// 更新日期过滤器
function updateDateFilter(dates) {
    const dateSelect = document.getElementById('filter-date');
    if (!dateSelect) return;
    
    // 获取当前状态
    const { currentDate } = repositoryModule.getState();
    
    // 使用文档片段优化DOM操作
    const fragment = document.createDocumentFragment();
    
    // 创建默认选项
    const defaultOption = document.createElement('option');
    defaultOption.value = '';
    defaultOption.textContent = '全部日期';
    fragment.appendChild(defaultOption);
    
    // 批量创建日期选项
    dates.forEach(date => {
        const option = document.createElement('option');
        option.value = date;
        option.textContent = date;
        // 设置选中状态
        if (date === currentDate) {
            option.selected = true;
        }
        fragment.appendChild(option);
    });
    
    // 一次性替换所有选项
    dateSelect.innerHTML = '';
    dateSelect.appendChild(fragment);
}

// 显示数据仓库数据
function displayRepositoryData(data, pagination) {
    const dataContainer = document.getElementById('repository-data');
    const paginationContainer = document.getElementById('pagination');
    
    if (data.length === 0) {
        dataContainer.innerHTML = `
            <div class="empty-state">
                <h3>没有找到数据</h3>
                <p>当前筛选条件下没有找到任何数据</p>
            </div>
        `;
        paginationContainer.innerHTML = '';
        return;
    }
    
    // 获取当前状态
    const { currentKeyword, currentDate } = repositoryModule.getState();
    
    // 创建表格容器
    const tableContainer = document.createElement('div');
    tableContainer.className = 'data-table-container';
    
    // 生成表格HTML
    const table = document.createElement('table');
    table.className = 'data-table';
    
    // 创建表头
    const thead = document.createElement('thead');
    thead.innerHTML = `
        <tr>
            <th>关键词</th>
            <th>标题</th>
            <th>摘要</th>
            <th>来源</th>
            <th>保存时间</th>
        </tr>
    `;
    table.appendChild(thead);
    
    // 创建表体 - 使用文档片段优化
    const tbody = document.createElement('tbody');
    const fragment = document.createDocumentFragment();
    
    data.forEach(item => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${item.keyword}</td>
            <td class="title-cell">
                <a href="${item.link}" target="_blank" rel="noopener">${item.title}</a>
            </td>
            <td>${item.abstract.substring(0, 100)}${item.abstract.length > 100 ? '...' : ''}</td>
            <td>${item.source}</td>
            <td>${item.created_at}</td>
        `;
        fragment.appendChild(row);
    });
    
    tbody.appendChild(fragment);
    table.appendChild(tbody);
    tableContainer.appendChild(table);
    
    // 一次性更新DOM
    dataContainer.innerHTML = '';
    dataContainer.appendChild(tableContainer);
    
    // 生成分页 - 使用事件委托优化
    createPagination(paginationContainer, pagination, currentKeyword, currentDate);
}

// 创建分页控件
function createPagination(container, pagination, keyword, date) {
    const totalPages = pagination.pages;
    const current = pagination.page;
    
    // 创建分页容器
    const paginationDiv = document.createElement('div');
    paginationDiv.className = 'pagination';
    
    // 创建上一页按钮
    const prevBtn = document.createElement('button');
    prevBtn.textContent = '上一页';
    prevBtn.disabled = current <= 1;
    prevBtn.addEventListener('click', () => {
        if (current > 1) {
            loadRepositoryData(current - 1, keyword, date);
        }
    });
    paginationDiv.appendChild(prevBtn);
    
    // 计算页码范围
    const startPage = Math.max(1, current - 2);
    const endPage = Math.min(totalPages, startPage + 4);
    
    // 添加页码按钮
    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.textContent = i;
        if (current === i) {
            pageBtn.className = 'active';
        }
        pageBtn.addEventListener('click', () => {
            loadRepositoryData(i, keyword, date);
        });
        paginationDiv.appendChild(pageBtn);
    }
    
    // 创建下一页按钮
    const nextBtn = document.createElement('button');
    nextBtn.textContent = '下一页';
    nextBtn.disabled = current >= totalPages;
    nextBtn.addEventListener('click', () => {
        if (current < totalPages) {
            loadRepositoryData(current + 1, keyword, date);
        }
    });
    paginationDiv.appendChild(nextBtn);
    
    // 一次性更新DOM
    container.innerHTML = '';
    container.appendChild(paginationDiv);
}

// 执行数据仓库筛选 - 使用防抖优化
function applyRepositoryFilters() {
    const keywordInput = document.getElementById('filter-keyword');
    const dateSelect = document.getElementById('filter-date');
    
    const keyword = keywordInput.value.trim();
    const date = dateSelect.value;
    
    // 使用防抖版本的加载函数
    loadRepositoryData(1, keyword, date);
}

// 防抖版本的筛选函数
const debouncedApplyFilters = utils.debounce(applyRepositoryFilters, 300);

// 初始化页面
function initPage() {
    // 页面加载性能优化：使用requestIdleCallback在浏览器空闲时初始化
    if (window.requestIdleCallback) {
        requestIdleCallback(() => {
            initPageContent();
        }, { timeout: 1000 });
    } else {
        // 回退方案
        setTimeout(initPageContent, 0);
    }
}

// 实际的页面初始化函数
function initPageContent() {
    // 登录页面初始化
    if (document.getElementById('login-form')) {
        const loginForm = document.getElementById('login-form');
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            // 添加表单验证
            const username = loginForm.querySelector('input[name="username"]').value.trim();
            const password = loginForm.querySelector('input[name="password"]').value;
            
            if (!username || !password) {
                notifications.error('请输入用户名和密码');
                return;
            }
            
            loginForm.submit();
        });
    }
    
    // 仪表盘页面初始化
    if (document.getElementById('dashboard')) {
        const searchButton = document.getElementById('search-button');
        const searchInput = document.getElementById('search-keyword');
        
        // 添加输入防抖
        searchInput.addEventListener('input', debouncedSearch);
        
        // 搜索按钮点击事件
        searchButton.addEventListener('click', performSearch);
        
        // 回车键搜索
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                performSearch();
            }
        });
        
        // 添加键盘快捷键支持
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + K 快速聚焦搜索框
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                searchInput.focus();
            }
        });
    }
    
    // 数据仓库页面初始化
    if (document.getElementById('data-repository')) {
        const filterButton = document.getElementById('filter-button');
        const resetButton = document.getElementById('reset-button');
        const keywordInput = document.getElementById('filter-keyword');
        const dateSelect = document.getElementById('filter-date');
        
        // 加载初始数据
        loadRepositoryData();
        
        // 添加输入防抖
        keywordInput.addEventListener('input', debouncedApplyFilters);
        dateSelect.addEventListener('change', debouncedApplyFilters);
        
        // 应用筛选按钮点击事件
        filterButton.addEventListener('click', applyRepositoryFilters);
        
        // 重置按钮点击事件
        resetButton.addEventListener('click', () => {
            keywordInput.value = '';
            dateSelect.value = '';
            loadRepositoryData(1, '', '');
        });
        
        // 回车键搜索
        keywordInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                applyRepositoryFilters();
            }
        });
        
        // 添加懒加载和无限滚动支持
        const observer = new IntersectionObserver((entries) => {
            const entry = entries[0];
            if (entry.isIntersecting) {
                // 当滚动到底部时自动加载更多
                const { currentPage } = repositoryModule.getState();
                const pagination = document.querySelector('.pagination');
                const nextButton = pagination?.querySelector('button:nth-last-child(1)');
                if (nextButton && !nextButton.disabled) {
                    nextButton.click();
                }
            }
        }, { threshold: 0.1 });
        
        // 观察底部元素
        const footer = document.querySelector('footer') || document.body;
        observer.observe(footer);
    }
    
    // 添加全局错误处理
    window.addEventListener('error', (e) => {
        console.error('页面错误:', e.error);
        // 可以选择是否显示给用户
        // notifications.error('页面发生错误，请刷新重试');
    });
    
    // 添加性能监控
    if (window.performance && window.performance.mark) {
        window.performance.mark('pageInitEnd');
    }
}

// 页面加载完成后初始化
window.addEventListener('DOMContentLoaded', initPage);