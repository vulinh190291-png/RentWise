-- Fresh installation only; MySQL >= 8.0.16, dedicated connection, never --force.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE rw_fresh_guard (
    ok BOOLEAN NOT NULL CONSTRAINT ck_empty_content_target CHECK (ok = TRUE)
);
INSERT INTO rw_fresh_guard
SELECT COALESCE(DATABASE() REGEXP '^rentwise_content_test_[a-z0-9_]+$',FALSE)
   AND NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema=DATABASE())
   AND NOT EXISTS (SELECT 1 FROM information_schema.routines WHERE routine_schema=DATABASE())
   AND NOT EXISTS (SELECT 1 FROM information_schema.events WHERE event_schema=DATABASE());
CREATE TABLE rentwise_schema_history (
    version INT PRIMARY KEY, description VARCHAR(200) NOT NULL,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
-- Same public base rows and foreign keys as compare-v0.1.sql, without its fixed target database.
-- Then apply compare-households-2025.sql followed by compare-households-2025-d3.sql
-- in the same schema; each file runs on a new connection.
CREATE TABLE city(id BIGINT PRIMARY KEY,slug VARCHAR(64) NOT NULL UNIQUE,name VARCHAR(80) NOT NULL);
CREATE TABLE metric(id BIGINT PRIMARY KEY,code VARCHAR(64) NOT NULL UNIQUE,name VARCHAR(120) NOT NULL,dimension VARCHAR(40) NOT NULL,kind VARCHAR(20) NOT NULL,INDEX idx_metric_dimension(dimension));
CREATE TABLE source(id BIGINT PRIMARY KEY,title VARCHAR(255) NOT NULL,url VARCHAR(1000) NOT NULL,checked_at DATE NOT NULL);
CREATE TABLE city_metric_value(id BIGINT PRIMARY KEY,city_id BIGINT NOT NULL,metric_id BIGINT NOT NULL,source_id BIGINT NOT NULL,text_value TEXT,numeric_value DECIMAL(18,4),period VARCHAR(80) NOT NULL,unit VARCHAR(80) NOT NULL,scope VARCHAR(255) NOT NULL,method VARCHAR(255) NOT NULL,UNIQUE KEY uq_city_metric(city_id,metric_id),FOREIGN KEY(city_id) REFERENCES city(id),FOREIGN KEY(metric_id) REFERENCES metric(id),FOREIGN KEY(source_id) REFERENCES source(id),INDEX idx_value_source(source_id));
INSERT INTO city VALUES (1,'beijing','北京');
INSERT INTO city VALUES (2,'shanghai','上海');
INSERT INTO city VALUES (3,'guangzhou','广州');
INSERT INTO city VALUES (4,'suzhou','苏州');
INSERT INTO city VALUES (5,'xiamen','厦门');
INSERT INTO city VALUES (6,'lijiang','丽江');
INSERT INTO city VALUES (7,'huangshan','黄山');
INSERT INTO city VALUES (8,'harbin','哈尔滨');
INSERT INTO metric VALUES (1,'geography','地理环境','geography','TEXT');
INSERT INTO metric VALUES (2,'housing','住房建筑','housing','TEXT');
INSERT INTO metric VALUES (3,'cost','居住成本','cost','NUMBER');
INSERT INTO metric VALUES (4,'transport','交通通勤','transport','NUMBER');
INSERT INTO metric VALUES (5,'employment','就业发展','employment','NUMBER');
INSERT INTO metric VALUES (6,'culture','文化生活','culture','TEXT');
INSERT INTO source VALUES (11,'北京市政府 · 北京概况','https://www.beijing.gov.cn/renwen/zt/','2026-11-14');
INSERT INTO city_metric_value VALUES (11,1,1,11,'华北平原北部，西北侧为山地。',NULL,'UNSPECIFIED','定性描述','城市背景','官方资料摘要');
INSERT INTO source VALUES (12,'北京市文物局 · 北京的四合院','https://wwj.beijing.gov.cn/bjww/resource/cms/article/bjww_362762/10837017/2020073115111634980.pdf','2026-11-14');
INSERT INTO city_metric_value VALUES (12,1,2,12,'房屋围绕庭院布置。这里讨论的是历史民居样本，并非北京当代住宅的统一形态。',NULL,'UNSPECIFIED','定性描述','传统四合院：历史样本，非全城住宅','官方资料摘要');
INSERT INTO source VALUES (16,'北京市文物局 · 北京的四合院','https://wwj.beijing.gov.cn/bjww/resource/cms/article/bjww_362762/10837017/2020073115111634980.pdf','2026-11-14');
INSERT INTO city_metric_value VALUES (16,1,6,16,'胡同中的四合院，是认识北京传统居住空间的一条线索。',NULL,'UNSPECIFIED','定性描述','传统四合院：历史样本，非全城住宅','官方资料摘要');
INSERT INTO source VALUES (21,'上海市政府 · 主体功能区规划（自然地理）','https://www.shanghai.gov.cn/nw31011/20200820/0001-31011_34545.html','2026-11-14');
INSERT INTO city_metric_value VALUES (21,2,1,21,'地处长江三角洲前缘。',NULL,'UNSPECIFIED','定性描述','城市背景','官方资料摘要');
INSERT INTO source VALUES (22,'上海市政府 · 石库门里弄建筑营造技艺','https://www.shanghai.gov.cn/huangpu/index.html','2026-11-14');
INSERT INTO city_metric_value VALUES (22,2,2,22,'天井、客堂与厢房沿纵深组织，布局紧凑。历史建筑样本不代表当前所有租住房屋。',NULL,'UNSPECIFIED','定性描述','石库门里弄住宅：历史样本，非全城住宅','官方资料摘要');
INSERT INTO source VALUES (26,'上海市政府 · 石库门里弄建筑营造技艺','https://www.shanghai.gov.cn/huangpu/index.html','2026-11-14');
INSERT INTO city_metric_value VALUES (26,2,6,26,'石库门里弄提供了观察上海历史居住空间的切口。',NULL,'UNSPECIFIED','定性描述','石库门里弄住宅：历史样本，非全城住宅','官方资料摘要');
INSERT INTO source VALUES (41,'中国天气网 · 苏州城市介绍（仅采用定性地理气候）','https://www.weather.com.cn/cityintro/101190401.shtml','2026-11-14');
INSERT INTO city_metric_value VALUES (41,4,1,41,'位于长江下游、太湖之滨，河湖密布。',NULL,'UNSPECIFIED','定性描述','城市背景','官方资料摘要');
INSERT INTO source VALUES (42,'UNESCO · 苏州古典园林','https://whc.unesco.org/en/list/813/','2026-11-14');
INSERT INTO city_metric_value VALUES (42,4,2,42,'以庭园空间组织景观与生活。它是特定历史样本，不等同于普通现代公寓的居住条件。',NULL,'UNSPECIFIED','定性描述','历史私家园林：历史样本，非全城住宅','官方资料摘要');
INSERT INTO source VALUES (46,'UNESCO · 苏州古典园林','https://whc.unesco.org/en/list/813/','2026-11-14');
INSERT INTO city_metric_value VALUES (46,4,6,46,'古典园林呈现了将自然景观融入有限空间的历史文化。',NULL,'UNSPECIFIED','定性描述','历史私家园林：历史样本，非全城住宅','官方资料摘要');
INSERT INTO rentwise_schema_history(version,description)
VALUES (1,'Fresh four-table city catalogue and original qualitative sources');
