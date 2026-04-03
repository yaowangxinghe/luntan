-- 初始化数据库脚本

-- 创建初始分类数据
INSERT INTO categories (name, description, sort_order, icon, is_active) VALUES
('技术讨论', '技术交流、问题求助、代码分享', 1, 'code', TRUE),
('生活分享', '日常生活、兴趣爱好、美食旅游', 2, 'coffee', TRUE),
('公告通知', '公司通知、系统公告', 3, 'bullhorn', TRUE),
('问答互助', '有问有答、互帮互助', 4, 'question', TRUE);

-- 创建测试管理员账户（仅开发环境使用）
-- 注意：生产环境应该通过 LDAP 认证，不应该使用本地密码
INSERT INTO users (username, email, password_hash, display_name, department, is_active, is_ldap_user) VALUES
('admin', 'admin@company.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS3MebAJu', '系统管理员', '技术部', TRUE, FALSE);
-- 默认密码：admin123 (bcrypt hash)

-- 创建示例帖子数据（可选）
-- INSERT INTO posts (user_id, category_id, title, content, content_type) VALUES
-- (1, 1, '欢迎使用公司内部论坛！', '这是第一篇帖子，欢迎大家使用...', 'markdown');
