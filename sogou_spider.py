#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网络数据抓取工具
用于通过互联网检索所需要的数据
"""

import json
import os
import time
import random
import csv
import requests
from bs4 import BeautifulSoup
import urllib.parse
from datetime import datetime


class SogouSpider:
    def __init__(self):
        # 初始化结果目录
        self.results_dir = 'results'
        
        # 确保结果目录存在
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
            
        # 初始化会话对象，用于保持cookie一致性
        self.session = requests.Session()
        
        # 用户代理列表
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/125.0'
        ]
        
        # 基础请求头
        self.base_headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'accept-encoding': 'gzip, deflate, br, zstd',
            'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
            'cache-control': 'max-age=0',
            'connection': 'keep-alive',
            'host': 'www.sogou.com',
            'referer': 'https://www.sogou.com/',
            'sec-ch-ua': '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'document',
            'sec-fetch-mode': 'navigate',
            'sec-fetch-site': 'same-origin',
            'sec-fetch-user': '?1',
            'upgrade-insecure-requests': '1'
        }
        
        # 初始化headers属性
        self.headers = self._generate_random_headers()
        
        # 基础Cookies
        self.base_cookies = {
            'ssuid': str(random.randint(1000000000, 9999999999)),
            'IPLOC': 'CN5100',
            'SUV': str(int(time.time() * 1000)) + str(random.randint(100, 999)),
            'SNUID': self._generate_snuid()
        }
        
        # 设置初始Cookies
        for key, value in self.base_cookies.items():
            self.session.cookies.set(key, value)
    
    def _generate_snuid(self):
        """生成随机的SNUID"""
        import hashlib
        return hashlib.md5(str(time.time() + random.random()).encode()).hexdigest().upper()
    
    def _generate_random_headers(self):
        """生成随机的请求头"""
        headers = self.base_headers.copy()
        headers['user-agent'] = random.choice(self.user_agents)
        headers['cookie'] = '; '.join([f'{k}={v}' for k, v in self.session.cookies.get_dict().items()])
        return headers
    
    def search(self, keyword, use_proxy=False):
        """搜索关键词并返回结果 - 保持与百度爬虫接口一致"""
        print(f"正在搜索关键词: {keyword}")
        
        # 发送实际的网络请求获取搜索结果
        results = self._fetch_search_results(keyword, page=1)
        
        # 随机延时，模拟用户浏览行为
        time.sleep(random.uniform(2.0, 5.0))
        
        return results
    
    def search_with_page(self, keyword, page=1, max_page=3):
        """搜索指定关键词，并支持分页"""
        all_results = []
        results_set = set()  # 用于去重
        
        # 初始化请求统计计数器
        request_count = 0
        
        try:
            for current_page in range(page, max_page + 1):
                print(f"正在搜索第 {current_page} 页...")
                
                # 增加请求计数
                request_count += 1
                
                # 根据请求次数自适应调整延时策略
                if request_count % 3 == 0:
                    long_sleep = random.uniform(8, 15)
                    print(f"连续请求 {request_count} 次，进行较长休息: {long_sleep:.2f} 秒")
                    time.sleep(long_sleep)
                elif request_count > 1:
                    # 普通请求间隔
                    sleep_time = self._get_adaptive_delay()
                    print(f"请求间隔延时: {sleep_time:.2f} 秒")
                    time.sleep(sleep_time)
                
                # 获取当前页的搜索结果
                results = self._fetch_search_results(keyword, current_page)
                
                # 如果没有结果，可能是没有更多内容了
                if not results:
                    print(f"第 {current_page} 页没有找到结果，停止搜索")
                    break
                
                # 去重处理
                new_results_count = 0
                for result in results:
                    # 使用URL作为唯一标识符进行去重
                    if result['url'] not in results_set:
                        results_set.add(result['url'])
                        all_results.append(result)
                        new_results_count += 1
                
                print(f"第 {current_page} 页搜索完成，新增 {new_results_count} 条结果")
                
                # 如果不是最后一页，添加智能随机延时
                if current_page < max_page:
                    # 模拟用户阅读和浏览行为的延时
                    page_sleep = random.uniform(2 + new_results_count * 0.2, 5 + new_results_count * 0.5)
                    print(f"模拟用户阅读页面，等待 {page_sleep:.2f} 秒后搜索下一页...")
                    time.sleep(page_sleep)
            
            # 搜索完成后，添加一个结束延时
            final_sleep = random.uniform(3, 8)
            print(f"搜索完成，最终延时: {final_sleep:.2f} 秒")
            time.sleep(final_sleep)
            
        except Exception as e:
            print(f"搜索过程中出错: {e}")
            import traceback
            traceback.print_exc()
        
        return all_results
    
    def _get_adaptive_delay(self):
        """根据时间、请求频率等因素生成自适应的延时"""
        # 获取当前小时
        current_hour = datetime.now().hour
        
        # 不同时段使用不同的延时策略
        if 8 <= current_hour < 22:  # 白天时段，用户活跃
            # 正态分布，均值1.5秒，标准差0.8秒
            delay = max(0.5, random.gauss(1.5, 0.8))
        else:  # 夜间时段，用户较少
            # 正态分布，均值2.5秒，标准差1.2秒
            delay = max(1.0, random.gauss(2.5, 1.2))
        
        # 加入一些随机性
        delay *= random.uniform(0.9, 1.3)
        
        return delay
    

    
    def _fetch_search_results(self, keyword, page=1):
        """从搜狗搜索获取真实的搜索结果"""
        # URL编码关键词
        encoded_keyword = urllib.parse.quote(keyword)
        
        # 构建搜狗搜索URL
        url = f"https://www.sogou.com/web?query={encoded_keyword}&_asf=www.sogou.com&_ast=&w=01019900&p=40040100&ie=utf8&from=index-nologin&s_from=index&sourceid=9_01_03&sessiontime={int(time.time() * 1000)}"
        
        if page > 1:
            url += f"&page={page}"
        
        print(f"请求URL: {url}")
        
        try:
            # 更新请求头
            self.headers = self._generate_random_headers()
            
            # 发送请求
            response = self.session.get(url, headers=self.headers, timeout=20)
            response.raise_for_status()
            
            # 保存响应内容到调试文件
            debug_filename = f'debug/debug_response_sogou_{keyword}.html'
            with open(debug_filename, 'w', encoding='utf-8') as f:
                f.write(response.text)
            print(f"已保存响应到调试文件: {debug_filename}")
            
            # 解析HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取结果
            results = self._extract_results(soup)
            
            print(f"从搜狗搜索提取到 {len(results)} 条结果")
            return results
            
        except Exception as e:
            print(f"获取搜索结果失败: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _extract_results(self, soup):
        """提取搜索结果"""
        results = []
        try:
            # 查找所有可能的结果容器
            result_containers = []
            
            # 尝试不同的选择器来查找结果
            selectors = [
                'div[class*="vrwrap"]',    # 普通结果
                'div[id*="sogou_vr"]',     # 带ID的结果
                'div[class*="result"]',    # 其他结果
                'div[class*="reactResult"]', # 新的React结果容器
                'div[class*="results"] > div'  # 结果容器的子元素
            ]
            
            for selector in selectors:
                containers = soup.select(selector)
                result_containers.extend(containers)
            
            # 去重
            unique_containers = []
            seen = set()
            for container in result_containers:
                container_str = str(container)
                if container_str not in seen:
                    seen.add(container_str)
                    unique_containers.append(container)
            
            for container in unique_containers:
                try:
                    # 提取标题和链接
                    h3 = container.find('h3', class_='vr-title')
                    if not h3:
                        # 尝试其他标题选择器
                        h3 = container.find('h3')
                    
                    a_tag = None
                    if h3:
                        a_tag = h3.find('a', attrs={'name': 'dttl'})
                        if not a_tag:
                            # 尝试找到第一个a标签
                            a_tag = h3.find('a')
                    
                    # 如果还是没找到，尝试直接在容器中找a标签
                    if not a_tag:
                        a_tag = container.find('a')
                    
                    if not a_tag:
                        continue
                    
                    title = a_tag.text.strip()
                    link = a_tag.get('href', '')
                    
                    # 解析链接
                    if link.startswith('/link?url='):
                        try:
                            import urllib.parse
                            import base64
                            
                            # 解析URL参数
                            parsed = urllib.parse.urlparse(link)
                            query_params = urllib.parse.parse_qs(parsed.query)
                            
                            if 'url' in query_params:
                                encoded_url = query_params['url'][0]
                                
                                # 尝试Base64解码
                                try:
                                    decoded_bytes = base64.b64decode(encoded_url)
                                    decoded_url = decoded_bytes.decode('utf-8')
                                    link = decoded_url
                                except Exception as e:
                                    print(f"Base64解码失败: {e}")
                                    
                        except Exception as e:
                            print(f"解析链接失败: {e}")
                    
                    # 确保链接是完整的URL
                    if link and not link.startswith(('http://', 'https://')):
                        if link.startswith('//'):
                            link = 'https:' + link
                        elif link.startswith('/'):
                            link = 'https://www.sogou.com' + link
                        else:
                            # 不是完整链接，跳过
                            continue
                    
                    # 提取摘要
                    abstract = ''
                    # 尝试不同的摘要选择器
                    abstract_selectors = [
                        'div[class*="fz-mid"]',  # 原始的摘要类
                        'div[class*="summary"]',
                        'p[class*="summary"]',
                        'div[class*="abstract"]',
                        'p[class*="abstract"]'
                    ]
                    
                    for sel in abstract_selectors:
                        abs_tag = container.select_one(sel)
                        if abs_tag:
                            abstract = abs_tag.text.strip()
                            break
                    
                    # 如果没有找到摘要，尝试获取容器内的所有文本
                    if not abstract:
                        abstract = container.text.strip()[:200]  # 限制长度
                    
                    # 提取封面图片 - 改进的图片提取逻辑
                    cover_url = ''
                    
                    import re
                    # 1. 查找所有div中的背景图片
                    all_divs_with_bg = container.find_all('div', style=re.compile(r'background-image', re.IGNORECASE))
                    for div in all_divs_with_bg:
                        bg_style = div.get('style', '')
                        bg_match = re.search(r'background-image\s*:\s*url\((.*?)\)', bg_style, re.IGNORECASE)
                        if bg_match:
                            bg_url = bg_match.group(1).strip('"\'')
                            if bg_url and (bg_url.startswith('http') or bg_url.startswith('//')):
                                cover_url = bg_url
                                break
                    
                    # 2. 如果没找到，查找所有img标签
                    if not cover_url:
                        all_imgs = container.find_all('img')
                        for img in all_imgs:
                            img_src = img.get('src', '')
                            if img_src and (img_src.startswith('http') or img_src.startswith('//')):
                                cover_url = img_src
                                break
                    
                    # 3. 尝试在特定的图片容器中查找
                    if not cover_url:
                        img_containers = container.select('div[class*="img"]')
                        for img_container in img_containers:
                            # 检查容器本身是否有背景图片
                            container_style = img_container.get('style', '')
                            if container_style:
                                bg_match = re.search(r'background-image\s*:\s*url\((.*?)\)', container_style, re.IGNORECASE)
                                if bg_match:
                                    bg_url = bg_match.group(1).strip('"\'')
                                    if bg_url and (bg_url.startswith('http') or bg_url.startswith('//')):
                                        cover_url = bg_url
                                        break
                            
                            # 检查容器内的img标签
                            img_tag = img_container.find('img')
                            if img_tag:
                                img_src = img_tag.get('src', '')
                                if img_src and (img_src.startswith('http') or img_src.startswith('//')):
                                    cover_url = img_src
                                    break
                    
                    # 处理搜狗的缩略图URL，提取原始图片URL
                    if cover_url:
                        # 处理sogoucdn的缩略图URL
                        if 'sogoucdn' in cover_url:
                            try:
                                import urllib.parse
                                parsed = urllib.parse.urlparse(cover_url)
                                query_params = urllib.parse.parse_qs(parsed.query)
                                if 'url' in query_params:
                                    # 提取并解码原始图片URL
                                    original_url = query_params['url'][0]
                                    cover_url = urllib.parse.unquote(original_url)
                            except Exception as e:
                                print(f"解析图片URL失败: {e}")
                                # 如果解析失败，使用原始缩略图URL
                                pass
                        
                        # 确保图片URL是完整的
                        if cover_url and not cover_url.startswith(('http://', 'https://')):
                            if cover_url.startswith('//'):
                                cover_url = 'https:' + cover_url
                            elif cover_url.startswith('/'):
                                cover_url = 'https://www.sogou.com' + cover_url
                    
                    # 只添加有意义的结果
                    if title and link:
                        results.append({
                            'title': title,
                            'url': link,
                            'abstract': abstract,
                            'cover_url': cover_url
                        })
                        
                except Exception as e:
                    print(f"提取结果出错: {e}")
                    import traceback
                    traceback.print_exc()
        
        except Exception as e:
            print(f"提取结果时出错: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return results
    
    def save_to_json(self, results, filename):
        """保存结果到JSON文件"""
        # 确保结果目录存在
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
        
        # 生成完整的文件路径
        file_path = os.path.join(self.results_dir, filename)
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"结果已保存到: {file_path}")
        except Exception as e:
            print(f"保存JSON文件失败: {e}")
    
    def save_to_csv(self, results, filename):
        """保存结果到CSV文件"""
        # 确保结果目录存在
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
        
        # 生成完整的文件路径
        file_path = os.path.join(self.results_dir, filename)
        
        if not results:
            print("没有结果可保存到CSV")
            return
        
        try:
            # 获取所有字段名
            fieldnames = ['title', 'url', 'abstract', 'cover_url']
            
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
            
            print(f"结果已保存到: {file_path}")
        except Exception as e:
            print(f"保存CSV文件失败: {e}")


