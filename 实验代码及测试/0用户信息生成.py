import sqlite3  # 导入sqlite3模块，用于数据库操作
import pandas as pd  # 导入pandas模块，用于数据处理
from faker import Faker  # 导入Faker模块，用于生成虚假数据

faker = Faker("zh_CN")  # 创建一个Faker对象，指定中文环境
class CreateUsers:
    # 定义一个创建用户的类
    def __init__(self, db_path='./users.db'):
        """构造方法，初始化数据库连接和数据列表"""#
        self.conn = sqlite3.connect(db_path)  # 连接到指定路径的sqlite数据库
        self.data = []  # 初始化数据列表
    def generate_users_data(self,numbers = 10):
        """生成指定数量的用户数据，因为测试不需要很多数据量，这里默认10个"""
        for i in range(numbers):       # 循环生成每个用户
            user_id = f"yh{i+1:05d}"   # 生成用户ID,格式:yh00001
            username = faker.name()    # 生成随机用户名
            password = f"pw{i+1:05d}"  # 生成密码，格式:pw00001
            email = faker.email()      # 生成随机邮箱
            self.data.append([user_id, username, password, email])  # 将用户信息添加到数据列表
        # print(self.data) # 打印数据列表
    def insert_users_csv(self):
        """将用户数据写入CSV文件，抓要是测试用"""
        data = pd.DataFrame(self.data, columns=['user_id', 'username', 'password', 'email'])  # 创建DataFrame对象
        data.to_csv("用户表.csv", index=False)  # 写入CSV文件，不保存索引
    def create_table(self):
        """创建数据库表"""
        sql = '''create table if not exists users(
                    user_id text primary key ,
                    username text not null,
                    password text not null,
                    email text
                )'''  # 创建users表，有用户ID，user_id, 用户名username, 密码password, 邮箱email信息
        self.conn.execute(sql)  # 执行SQL语句
        self.conn.commit()  # 提交事务
        print("数据库表创建成功")

    def insert_users_table(self):
        """将用户数据插入数据库表"""
        if not self.data:   # 如果数据列表为空，可以读取csv文件中的数据信息
            self.data = pd.read_csv("用户表.csv").values.tolist()  # 从CSV文件读取数据
        cursor = self.conn.cursor()  # 获取数据库游标
        inserted = 0  # 记录插入的数据条数
        for row in self.data:  # 遍历每一行用户数据
            user_id, username, password, email= row  # 解包用户信息
            # 判断信息是否已经存在
            cursor.execute("select 1 from users where user_id = ?", (user_id,))  # 查询用户是否已存在
            if cursor.fetchone():  # 如果已存在则continue跳过，不执行插入操作
                continue
            cursor.execute("insert into users (user_id, username, password, email) values (?, ?, ?, ?)",(user_id, username, password, email))  # 插入用户数据
            inserted += 1   # 插入计数加1
        self.conn.commit()  # 提交事务
        print(f"成功插入 {inserted} 条数据")  # 打印插入结果



    def close(self):
        """关闭数据库连接"""
        self.conn.close()

if __name__ == "__main__":  # 主程序入口
    cu_info = CreateUsers()  # 创建CreateUsers对象
    # cu_info.create_table()     # 创建表，需要先创建好在插入数据，不然会验证是否存在用户信息时没有存在users表，会报错
    cu_info.generate_users_data()    # 生成用户数据
    cu_info.insert_users_csv() # 将用户数据写入CSV文件
    cu_info.insert_users_table()  # 插入用户数据到表
    cu_info.close()  # 关闭数据库连接
