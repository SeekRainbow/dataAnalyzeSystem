#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能瞭望数据分析处理系统 - 主应用文件
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
import os
import datetime
from models import db, User, SearchResult, init_db

# 创建Flask应用实例
app = Flask(__name__)

# 配置应用
app.config['SECRET_KEY'] = os.urandom(24)  # 用于会话加密的密钥
# 使用绝对路径确保数据库文件在正确位置
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(os.getcwd(), 'pachong.db')  # SQLite数据库路径
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # 禁用修改追踪

# 尝试导入百度爬虫类，如果失败则创建一个模拟爬虫类
try:
    from baidu_spider import BaiduSpider
    app.logger.info('成功导入百度爬虫模块')
except ImportError:
    # 创建一个模拟的BaiduSpider类，用于测试和演示
    app.logger.warning('无法导入百度爬虫模块，使用模拟爬虫类')
    class MockBaiduSpider:
        def __init__(self):
            pass
        
        def search(self, keyword):
            import random
            # 生成模拟数据
            mock_results = []
            for i in range(10):
                mock_results.append({
                    'title': f'{keyword} - 相关结果 {i+1}',
                    'abstract': f'这是关于 {keyword} 的模拟摘要内容。该内容包含了关键词的相关信息，用于演示搜索结果的展示效果。',
                    'link': f'https://example.com/search?q={keyword}&result={i+1}',
                    'source': random.choice(['百度百科', '百度新闻', '百度贴吧', '百度知道']),
                    'date': f'2024-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}'
                })
            return mock_results
    
    BaiduSpider = MockBaiduSpider

# 尝试导入搜狗爬虫类，如果失败则创建一个模拟爬虫类
try:
    from sogou_spider import SogouSpider
    app.logger.info('成功导入搜狗爬虫模块')
except ImportError:
    # 创建一个模拟的SogouSpider类，用于测试和演示
    app.logger.warning('无法导入搜狗爬虫模块，使用模拟爬虫类')
    class MockSogouSpider:
        def __init__(self):
            pass
        
        def search(self, keyword, page=1):
            import random
            # 生成模拟数据
            mock_results = []
            for i in range(5):
                mock_results.append({
                    'title': f'{keyword} - 搜狗搜索结果 {i+1}',
                    'abstract': f'这是关于 {keyword} 的搜狗搜索模拟摘要。包含了关键词的相关信息和内容概述。',
                    'link': f'https://sogou.com/search?q={keyword}&result={i+1}',
                    'source': '搜狗搜索',
                    'date': f'2024-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}'
                })
            return mock_results
    
    SogouSpider = MockSogouSpider

# 初始化数据库
init_db(app)

# 初始化登录管理器
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # 设置登录页面的路由
login_manager.login_message = '请先登录后再访问该页面'

# 初始化爬虫实例
spiders = {
    'baidu': BaiduSpider(),
    'sougou': SogouSpider()
}
# 默认使用百度爬虫
spider = spiders['baidu']


@login_manager.user_loader
def load_user(user_id):
    """根据用户ID加载用户对象"""
    return User.query.get(int(user_id))


def update_user_last_login(user):
    """更新用户最后登录时间"""
    user.last_login = datetime.datetime.utcnow()
    db.session.commit()


@app.route('/')
def index():
    """首页路由"""
    # 如果用户已登录，重定向到后台主页
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    # 否则重定向到登录页面
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面路由"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # 查询用户
        user = User.query.filter_by(username=username).first()
        
        # 验证用户和密码
        if user and user.check_password(password):
            # 登录用户
            login_user(user)
            # 更新最后登录时间
            update_user_last_login(user)
            # 重定向到后台主页
            return redirect(url_for('dashboard'))
        else:
            # 登录失败，显示错误消息
            flash('用户名或密码错误', 'danger')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """登出路由"""
    logout_user()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    """后台主页路由"""
    return render_template('dashboard.html', current_user=current_user)





@app.route('/api/search', methods=['POST'])
def api_search(): # 移除登录要求，方便API调用
    """搜索API路由 - 支持多搜索引擎，可同时使用多个爬虫"""
    try:
        # 获取请求数据
        data = request.get_json()
        keyword = data.get('keyword', '').strip()
        engine = data.get('engine', 'all').lower()  # 默认使用所有搜索引擎，支持'all'同时使用所有引擎
        page = data.get('page', 1)  # 页码参数
        
        if not keyword:
            return jsonify({
                'success': False,
                'message': '搜索关键词不能为空'
            }), 400
        
        # 验证搜索引擎类型
        if engine != 'all' and engine not in spiders:
            return jsonify({
                'success': False,
                'message': f'不支持的搜索引擎: {engine}，请使用 baidu、sougou 或 all'
            }), 400
        
        # 日志记录搜索操作
        username = current_user.username if current_user.is_authenticated else '匿名用户'
        
        # 格式化结果，确保所有字段都存在
        formatted_results = []
        
        # 确定要使用的引擎列表
        engines_to_use = ['baidu', 'sougou'] if engine == 'all' else [engine]
        
        total_results = 0
        
        # 遍历所有要使用的引擎
        for current_engine in engines_to_use:
            app.logger.info(f'用户 {username} 使用 {current_engine} 搜索关键词: {keyword}，页码: {page}')
            
            # 获取对应爬虫实例
            selected_spider = spiders[current_engine]
            
            # 处理不同爬虫的参数差异
            if current_engine == 'baidu':
                search_results = selected_spider.search(keyword)
            else:  # sougou
                search_results = selected_spider.search(keyword)
            
            # 为每个结果添加明确的来源标记
            for i, result in enumerate(search_results):
                # 处理字段映射，确保链接字段正确
                link = result.get('link', '')
                if not link:
                    link = result.get('url', '')  # 兼容使用'url'字段的爬虫（如搜狗）
                # 确保链接有效性
                if not link or link == '#':
                    link = '#'
                
                # 根据引擎设置显示的来源名称
                source_name = '百度' if current_engine == 'baidu' else '搜狗'
                
                # 为没有图片的结果设置默认图片
                cover_url = result.get('cover_url', '')
                if not cover_url:
                    cover_url = 'https://picsum.photos/seed/{}/120/80'.format(hash(keyword + str(i)) % 1000)
                
                formatted_result = {
                    'title': result.get('title', '无标题'),
                    'abstract': result.get('abstract', '无摘要信息'),
                    'link': link,
                    'cover_url': cover_url,
                    'source': source_name,  # 显示中文来源名称
                    'date': result.get('date', ''),
                    'engine': current_engine  # 保持英文引擎标识用于内部逻辑
                }
                formatted_results.append(formatted_result)
            
            total_results += len(search_results)
        
        return jsonify({
            'success': True,
            'message': f'搜索完成，共找到 {total_results} 条结果',
            'data': formatted_results,
            'keyword': keyword,
            'engine': engine,
            'page': page,
            'engines_used': engines_to_use  # 添加使用的引擎信息
        })
    
    except Exception as e:
        app.logger.error(f'搜索过程中发生错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'搜索过程中发生错误: {str(e)}'
        }), 500


@app.route('/api/save_results', methods=['POST'])
@login_required
def api_save_results():
    """保存搜索结果到数据库API路由 - 实现批量保存功能"""
    try:
        # 获取请求数据
        data = request.get_json()
        keyword = data.get('keyword', '').strip()
        results = data.get('results', [])
        
        if not keyword or not results:
            return jsonify({
                'success': False,
                'message': '缺少必要的参数'
            }), 400
        
        # 日志记录保存操作
        app.logger.info(f'用户 {current_user.username} 开始保存 {len(results)} 条搜索结果，关键词: {keyword}')
        
        # 保存结果到数据库 - 允许重复保存相同内容
        saved_count = 0
        
        for result in results:
            
            # 创建搜索结果记录
            search_result = SearchResult(
                keyword=keyword,
                title=result.get('title', '无标题'),
                link=result.get('link', '#'),
                abstract=result.get('abstract', '无摘要'),
                cover_url=result.get('cover_url', ''),
                source=result.get('source', '百度'),
                date=result.get('date', ''),
                user_id=current_user.id,
                created_at=datetime.datetime.utcnow()
            )
            db.session.add(search_result)
            saved_count += 1
        
        # 提交事务
        db.session.commit()
        
        # 记录成功保存的日志
        app.logger.info(f'用户 {current_user.username} 成功保存 {saved_count} 条结果')
        
        message = f'成功保存 {saved_count} 条结果到数据库'
        return jsonify({
            'success': True,
            'message': message,
            'saved_count': saved_count
        })
    
    except Exception as e:
        # 发生错误时回滚事务
        db.session.rollback()
        app.logger.error(f'保存数据时发生错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'保存数据时发生错误: {str(e)}'
        }), 500




@app.route('/api/data_repository', methods=['GET'])
@login_required
def api_data_repository():
    """数据仓库API接口 - 支持按日期和关键词检索"""
    try:
        # 获取查询参数
        keyword = request.args.get('keyword', '').strip()
        start_date = request.args.get('start_date', '')
        end_date = request.args.get('end_date', '')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        # 构建查询
        query = SearchResult.query.filter_by(user_id=current_user.id)
        
        # 如果有关键词搜索
        if keyword:
            query = query.filter(
                db.or_(
                    SearchResult.title.like(f'%{keyword}%'),
                    SearchResult.abstract.like(f'%{keyword}%'),
                    SearchResult.keyword.like(f'%{keyword}%')
                )
            )
        
        # 如果有日期范围搜索
        if start_date:
            try:
                start_datetime = datetime.datetime.strptime(start_date, '%Y-%m-%d')
                query = query.filter(SearchResult.created_at >= start_datetime)
            except ValueError:
                pass  # 忽略无效的日期格式
        
        if end_date:
            try:
                # 结束日期设置为当天的最后一刻
                end_datetime = datetime.datetime.strptime(end_date, '%Y-%m-%d')
                end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
                query = query.filter(SearchResult.created_at <= end_datetime)
            except ValueError:
                pass  # 忽略无效的日期格式
        
        # 按创建时间倒序排序
        query = query.order_by(SearchResult.created_at.desc())
        
        # 分页查询
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # 转换为字典列表
        results = []
        for item in pagination.items:
            results.append({
                'id': item.id,
                'keyword': item.keyword,
                'title': item.title,
                'link': item.link,
                'abstract': item.abstract,
                'cover_url': item.cover_url,
                'source': item.source,
                'date': item.date,
                'created_at': item.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # 计算关键词数量（不重复）
        keyword_query = SearchResult.query.filter_by(user_id=current_user.id)
        
        # 如果有关键词搜索，也应用到关键词统计
        if keyword:
            keyword_query = keyword_query.filter(
                db.or_(
                    SearchResult.title.like(f'%{keyword}%'),
                    SearchResult.abstract.like(f'%{keyword}%'),
                    SearchResult.keyword.like(f'%{keyword}%')
                )
            )
        
        # 计算不重复关键词数量
        unique_keywords = query.distinct(SearchResult.keyword).count()
        
        # 计算今日新增记录数量
        today = datetime.datetime.utcnow().date()
        today_start = datetime.datetime(today.year, today.month, today.day)
        today_records = SearchResult.query.filter(
            SearchResult.user_id == current_user.id,
            SearchResult.created_at >= today_start
        ).count()
        
        # 如果有关键词搜索，也应用到今日新增统计
        if keyword:
            today_records = SearchResult.query.filter(
                SearchResult.user_id == current_user.id,
                SearchResult.created_at >= today_start,
                db.or_(
                    SearchResult.title.like(f'%{keyword}%'),
                    SearchResult.abstract.like(f'%{keyword}%'),
                    SearchResult.keyword.like(f'%{keyword}%')
                )
            ).count()
        
        # 返回结果
        return jsonify({
            'success': True,
            'data': results,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page,
            'per_page': per_page,
            'stats': {
                'unique_keywords': unique_keywords,
                'today_records': today_records
            }
        })
    
    except Exception as e:
        app.logger.error(f'数据仓库查询错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'查询数据时发生错误: {str(e)}'
        }), 500


@app.route('/api/delete_result/<int:result_id>', methods=['DELETE'])
def api_delete_result(result_id):
    """删除保存的数据API路由 - 支持权限控制"""
    # 确保返回JSON而不是HTML页面
    if not current_user.is_authenticated:
        return jsonify({
            'success': False,
            'message': '用户未登录',
            'deleted_id': None
        }), 401
        
    try:
        # 查找对应的搜索结果
        search_result = SearchResult.query.get(result_id)
        
        # 检查记录是否存在
        if not search_result:
            return jsonify({
                'success': False,
                'message': '记录不存在'
            }), 404
        
        # 权限控制：确保用户只能删除自己的数据
        if search_result.user_id != current_user.id:
            app.logger.warning(f'用户 {current_user.username} 尝试删除不属于自己的记录 ID: {result_id}')
            return jsonify({
                'success': False,
                'message': '无权删除此记录'
            }), 403
        
        # 删除记录
        db.session.delete(search_result)
        db.session.commit()
        
        # 记录操作日志
        app.logger.info(f'用户 {current_user.username} 成功删除记录 ID: {result_id}')
        
        return jsonify({
            'success': True,
            'message': '记录删除成功',
            'deleted_id': result_id
        })
    
    except Exception as e:
        # 发生错误时回滚事务
        db.session.rollback()
        app.logger.error(f'删除记录时发生错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': f'删除记录时发生错误: {str(e)}'
        }), 500


@app.route('/api/keywords', methods=['GET'])
@login_required
def get_keywords():
    """获取所有搜索过的关键词"""
    try:
        from sqlalchemy import func
        # 查询所有不重复的关键词，按使用频率降序排列
        keywords = db.session.query(
            SearchResult.keyword,
            func.count(SearchResult.id).label('count')
        ).filter_by(user_id=current_user.id)
        keywords = keywords.group_by(SearchResult.keyword)
        keywords = keywords.order_by(db.desc('count')).all()
        
        # 转换为字典格式
        keywords_list = [{'keyword': kw[0], 'count': kw[1]} for kw in keywords]
        
        return jsonify({
            'success': True,
            'keywords': keywords_list
        })
    except Exception as e:
        app.logger.error(f"获取关键词失败: {str(e)}")
        return jsonify({'success': False, 'message': '获取关键词失败'}), 500


@app.route('/api/keywords/<path:keyword>', methods=['DELETE'])
@login_required
def delete_keyword(keyword):
    """删除指定关键词的所有搜索结果"""
    try:
        from urllib.parse import unquote
        
        # 解码URL参数
        keyword = unquote(keyword)
        
        # 删除所有包含该关键词的搜索结果
        deleted_count = SearchResult.query.filter(
            SearchResult.user_id == current_user.id,
            SearchResult.keyword == keyword
        ).delete()
        
        db.session.commit()
        
        app.logger.info(f"用户 {current_user.username} 删除了关键词 '{keyword}' 的 {deleted_count} 条记录")
        
        return jsonify({
            'success': True,
            'message': f'成功删除关键词 "{keyword}" 的 {deleted_count} 条记录',
            'deleted_count': deleted_count
        })
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"删除关键词失败: {str(e)}")
        return jsonify({'success': False, 'message': '删除关键词失败'}), 500


@app.route('/data_repository')
@login_required
def data_repository():
    """数据仓库页面"""
    return render_template('data_repository.html', title='数据仓库')


@app.context_processor
def inject_navbar():
    """注入导航栏所需的数据"""
    return {
        'app_name': '智能瞭望数据分析处理系统',
        'current_year': datetime.datetime.now().year
    }


if __name__ == '__main__':
    # 确保数据库目录存在
    os.makedirs('database', exist_ok=True)
    
    # 启动应用
    app.run(
        host='0.0.0.0',
        port=5001,
        debug=False
    )