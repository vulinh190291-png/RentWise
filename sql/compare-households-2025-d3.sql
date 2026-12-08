-- D3 approved 2025 household observations. Run as one mysql batch, on a new
-- connection, without --force. No stored procedure, DDL on base tables or UPDATE.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE d3_guard (
  ok_db BOOLEAN CONSTRAINT ck_d3_content_db CHECK (ok_db = 1),
  ok_tables BOOLEAN CONSTRAINT ck_d3_innodb CHECK (ok_tables = 1),
  ok_metrics BOOLEAN CONSTRAINT ck_d3_metric_contract CHECK (ok_metrics = 1),
  ok_targets BOOLEAN CONSTRAINT ck_d3_targets CHECK (ok_targets = 1),
  ok_sources BOOLEAN CONSTRAINT ck_d3_source_conflict CHECK (ok_sources = 1),
  ok_values BOOLEAN CONSTRAINT ck_d3_observation_conflict CHECK (ok_values = 1)
);
INSERT INTO d3_guard(ok_db)
SELECT COALESCE(DATABASE() = 'rentwise_content_v04' OR DATABASE() REGEXP '^rentwise_content_test_[a-z0-9_]+$', FALSE);
CREATE TEMPORARY TABLE d3_sources (
  id BIGINT PRIMARY KEY, title VARCHAR(255) NOT NULL, url VARCHAR(1000) NOT NULL
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE TEMPORARY TABLE d3_observations (
  slug VARCHAR(64) NOT NULL, code VARCHAR(64) NOT NULL, source_id BIGINT NOT NULL,
  amount INT NOT NULL CHECK (amount > 0), PRIMARY KEY(slug,code)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
INSERT INTO d3_sources VALUES
(202504, '2025年广州市国民经济和社会发展统计公报', 'https://tjj.gz.gov.cn/stats_newtjyw/tjsj/tjgb/qstjgb/content/post_10800227.html'),
(202505, '2025年厦门市国民经济和社会发展统计公报', 'https://tjj.xm.gov.cn/tjzl/ndgb/202603/t20260325_2991064.htm'),
(202506, '2025年丽江市国民经济和社会发展统计公报', 'https://www.lijiang.gov.cn/ljsrmzf/c102168/202602/1c3d668336f84078807cc0cdf06ace39.shtml'),
(202507, '淮北市12月份统计数据资料手册（2025年1—12月）', 'https://tj.huaibei.gov.cn/group3/M00/06/4D/CqETMmmfmCiAAhSoABIh8Iyodqw933.pdf#page=55'),
(202508, '2025年哈尔滨市国民经济和社会发展统计公报', 'https://www.harbin.gov.cn/haerbin/c104569/202606/c01_1129059.shtml');
INSERT INTO d3_observations VALUES
('guangzhou', 'cost', 202504, 49177),
('guangzhou', 'employment', 202504, 80591),
('xiamen', 'cost', 202505, 51352),
('xiamen', 'employment', 202505, 77762),
('lijiang', 'cost', 202506, 22082),
('lijiang', 'employment', 202506, 28556),
('huangshan', 'employment', 202507, 39114),
('harbin', 'employment', 202508, 39817);
SET @period = '2025全年', @unit = '元/人·年', @scope = '全市常住居民（城乡合计）',
    @method = '住户收支与生活状况调查，年度人均金额', @checked = '2026-12-08';

CREATE TEMPORARY TABLE d3_expected (
  id BIGINT PRIMARY KEY, city_id BIGINT NOT NULL, metric_id BIGINT NOT NULL,
  source_id BIGINT NOT NULL, amount INT NOT NULL, UNIQUE(city_id,metric_id)
);
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
START TRANSACTION;
INSERT INTO d3_guard(ok_tables)
SELECT COUNT(*) = 4 FROM information_schema.tables WHERE table_schema=DATABASE()
  AND table_name IN ('city','metric','source','city_metric_value') AND engine='InnoDB';
-- Require the established household definitions before inserting into the two dimensions.
INSERT INTO d3_guard(ok_metrics)
SELECT COUNT(*) = 2 FROM metric WHERE kind='NUMBER' AND dimension=code AND
  ((id=3 AND code='cost' AND BINARY name=BINARY '全体居民人均消费支出') OR
   (id=5 AND code='employment' AND BINARY name=BINARY '全体居民人均可支配收入'));
INSERT INTO d3_expected
SELECT s.id*10+m.id,c.id,m.id,s.id,o.amount FROM d3_observations o
JOIN city c ON BINARY c.slug=BINARY o.slug JOIN metric m ON BINARY m.code=BINARY o.code
JOIN d3_sources s ON s.id=o.source_id WHERE m.id IN (3,5);
INSERT INTO d3_guard(ok_targets)
SELECT (SELECT COUNT(*) FROM d3_expected)=(SELECT COUNT(*) FROM d3_observations);
-- Print existing assignments before any persistent write.
SELECT c.slug,m.code,v.id,v.numeric_value,v.period,v.unit,v.scope,v.method,v.source_id
FROM d3_expected e JOIN city c ON c.id=e.city_id JOIN metric m ON m.id=e.metric_id
LEFT JOIN city_metric_value v ON v.city_id=e.city_id AND v.metric_id=e.metric_id ORDER BY c.slug,m.id;
INSERT INTO d3_guard(ok_sources)
SELECT NOT EXISTS (SELECT 1 FROM d3_sources h JOIN source s ON s.id=h.id OR BINARY s.url=BINARY h.url
  WHERE s.id<>h.id OR BINARY s.title<>BINARY h.title OR BINARY s.url<>BINARY h.url OR s.checked_at<>@checked);
INSERT INTO d3_guard(ok_values)
SELECT NOT EXISTS (SELECT 1 FROM d3_expected e JOIN city_metric_value v
  ON v.id=e.id OR (v.city_id=e.city_id AND v.metric_id=e.metric_id)
  WHERE v.id<>e.id OR v.city_id<>e.city_id OR v.metric_id<>e.metric_id OR v.source_id<>e.source_id
     OR NOT(v.numeric_value <=> e.amount) OR v.text_value IS NOT NULL OR BINARY v.period<>BINARY @period
     OR BINARY v.unit<>BINARY @unit OR BINARY v.scope<>BINARY @scope OR BINARY v.method<>BINARY @method);
INSERT INTO source(id,title,url,checked_at)
SELECT h.id,h.title,h.url,@checked FROM d3_sources h WHERE NOT EXISTS (SELECT 1 FROM source s WHERE s.id=h.id);
INSERT INTO city_metric_value(id,city_id,metric_id,source_id,numeric_value,period,unit,scope,method)
SELECT e.id,e.city_id,e.metric_id,e.source_id,e.amount,@period,@unit,@scope,@method
FROM d3_expected e WHERE NOT EXISTS (SELECT 1 FROM city_metric_value v WHERE v.city_id=e.city_id AND v.metric_id=e.metric_id);
COMMIT;
SELECT c.slug,m.name,v.numeric_value,v.period,v.unit,v.scope,v.method,s.title,s.url,s.checked_at
FROM d3_expected e JOIN city_metric_value v ON v.id=e.id JOIN source s ON s.id=v.source_id
JOIN city c ON c.id=v.city_id JOIN metric m ON m.id=v.metric_id ORDER BY c.slug,m.id;
