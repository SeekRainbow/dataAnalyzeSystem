#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库模型定义
"""

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from datetime import datetime
import hashlib

# 创建数据库实例
db = SQLAlchemy()
db.or_ = or_


class User(db.Model):
    """用户表模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def __init__(self, username, password):
        self.username = username
        self.password = self._hash_password(password)
    
    def _hash_password(self, password):
        """密码加密"""
        # 使用SHA256加密密码
        return hashlib.sha256(password.encode('utf-8')).hexdigest()
    
    def check_password(self, password):
        """验证密码"""
        return self.password == self._hash_password(password)
    
    def is_active(self):
        """用户是否激活"""
        return True
    
    def is_authenticated(self):
        """用户是否已认证"""
        return True
    
    def is_anonymous(self):
        """是否为匿名用户"""
        return False
    
    def get_id(self):
        """获取用户ID"""
        return str(self.id)
    
    def __repr__(self):
        return f'<User {self.username}>'


class SearchResult(db.Model):
    """搜索结果表模型"""
    
    id = db.Column(db.Integer, primary_key=True)
    keyword = db.Column(db.String(255), nullable=False, index=True)
    title = db.Column(db.String(500), nullable=False)
    link = db.Column(db.String(1000))
    abstract = db.Column(db.Text)
    cover_url = db.Column(db.String(1000))
    source = db.Column(db.String(100), default='百度', nullable=True)
    date = db.Column(db.String(20), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # 定义与User的关系
    user = db.relationship('User', backref=db.backref('search_results', lazy=True))
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'keyword': self.keyword,
            'title': self.title,
            'link': self.link,
            'abstract': self.abstract,
            'cover_url': self.cover_url,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'source': self.source
        }
    
    def __repr__(self):
        return f'<SearchResult {self.keyword}: {self.title[:50]}>'


def init_db(app):
    """初始化数据库"""
    # 绑定应用
    db.init_app(app)
    
    # 创建所有表
    with app.app_context():
        db.create_all()
        
        # 检查是否已有管理员账户，如果没有则创建
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            # 创建默认管理员账户，密码为admin888
            admin = User(username='admin', password='admin888')
            db.session.add(admin)
            db.session.commit()
            print("默认管理员账户创建成功: admin/admin888")
        else:
            print("管理员账户已存在")