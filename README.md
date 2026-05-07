AI编码拍卖演示——Python与Java
一个演示应用，比较了Python（FastAPI）和Java（Spring Boot）中的AI辅助编码，展示了强类型语言如何为AI生成的代码提供更好的保护。

概述
本项目演示了Python和Java中相同的拍卖系统实现，旨在突出以下关键差异：

类型安全与验证
错误处理
十进制精度
空/无处理
运行时与编译时错误检测

1. 启动Python后端
cd python-backend
pip install -r requirements.txt
python main.py
Python 后端将于 http://localhost:8000 启动

2. 启动Java后端
cd java-backend
mvn spring-boot:run
Java 后端将从 http://localhost:8080 启动

3. 开放前端
在浏览器中打开或在任何静态服务器上提供：web/index.html

cd web
python -m http.server 3000
# Then open http://localhost:3000



运行测试
Java 测试
Java 后端包含了使用 JUnit 5 和 Mockito 的全面单元测试套件：

cd java-backend
# Run all tests
mvn test

# Run specific test class
mvn test -Dtest=AuctionServiceTest
Python 测试
Python 后端包含一个等效的测试套件，使用 pytest：

cd python-backend
# Install test dependencies (included in requirements.txt)
pip install -r requirements.txt

# Run all tests
pytest test_auction_service.py -v
API 端点
两个后端实现相同的 REST API：

GET /api/health- 健康检查
GET /api/auctions- 列出所有拍卖
POST /api/auctions- 创建新拍卖
GET /api/auctions/{id}- 获取拍卖详情
POST /api/auctions/{id}/bid- 出价
GET /api/auctions/{id}/bids- 获取竞标历史
POST /api/auctions/{id}/close- 闭门拍卖
DELETE /api/reset- 重置数据库（仅演示）
