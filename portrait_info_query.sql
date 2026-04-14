-- =====================================================
-- 人群画像数据查询SQL
-- 将portrait_info长表数据转换为Excel宽表格式
-- =====================================================

-- 1. 查看所有数据（长表格式）
SELECT
    room_id,
    user_type,
    distribution_type,
    dimension_name,
    display_name,
    value
FROM portrait_info
ORDER BY room_id, user_type, distribution_type, display_name;


-- =====================================================
-- 2. 转换为宽表格式（类似Excel结构）
-- =====================================================

-- 2.1 性别分布宽表
SELECT
    room_id,
    user_type,
    MAX(CASE WHEN dimension_name = 'gender_male' THEN value END) AS '男',
    MAX(CASE WHEN dimension_name = 'gender_female' THEN value END) AS '女'
FROM portrait_info
WHERE distribution_type = '性别'
GROUP BY room_id, user_type;


-- 2.2 年龄分布宽表
SELECT
    room_id,
    user_type,
    MAX(CASE WHEN dimension_name = 'age_18_24' THEN value END) AS '18-24',
    MAX(CASE WHEN dimension_name = 'age_25_30' THEN value END) AS '25-30',
    MAX(CASE WHEN dimension_name = 'age_31_35' THEN value END) AS '31-35',
    MAX(CASE WHEN dimension_name = 'age_36_40' THEN value END) AS '36-40',
    MAX(CASE WHEN dimension_name = 'age_41_45' THEN value END) AS '41-45',
    MAX(CASE WHEN dimension_name = 'age_46_50' THEN value END) AS '46-50',
    MAX(CASE WHEN dimension_name = 'age_50_plus' THEN value END) AS '50+'
FROM portrait_info
WHERE distribution_type = '年龄'
GROUP BY room_id, user_type;


-- 2.3 地域分布宽表
SELECT
    room_id,
    user_type,
    MAX(CASE WHEN dimension_name = 'region_henan' THEN value END) AS '河南',
    MAX(CASE WHEN dimension_name = 'region_hebei' THEN value END) AS '河北',
    MAX(CASE WHEN dimension_name = 'region_guangdong' THEN value END) AS '广东',
    MAX(CASE WHEN dimension_name = 'region_shandong' THEN value END) AS '山东',
    MAX(CASE WHEN dimension_name = 'region_jiangsu' THEN value END) AS '江苏'
FROM portrait_info
WHERE distribution_type = '地域'
GROUP BY room_id, user_type;


-- 2.4 策略人群分布宽表
SELECT
    room_id,
    user_type,
    MAX(CASE WHEN dimension_name = 'strategy_youth_town' THEN value END) AS '小镇青年',
    MAX(CASE WHEN dimension_name = 'strategy_elder_town' THEN value END) AS '小镇中老年',
    MAX(CASE WHEN dimension_name = 'strategy_zera' THEN value END) AS 'z时代',
    MAX(CASE WHEN dimension_name = 'strategy_elegant_mom' THEN value END) AS '精致妈妈',
    MAX(CASE WHEN dimension_name = 'strategy_new_white' THEN value END) AS '新锐白领',
    MAX(CASE WHEN dimension_name = 'strategy_senior_middle' THEN value END) AS '资深中产',
    MAX(CASE WHEN dimension_name = 'strategy_urban_blue' THEN value END) AS '都市蓝领',
    MAX(CASE WHEN dimension_name = 'strategy_urban_silver' THEN value END) AS '都市银发'
FROM portrait_info
WHERE distribution_type = '策略人群'
GROUP BY room_id, user_type;


-- =====================================================
-- 3. 完整宽表（一次查询输出Excel格式）
-- =====================================================
SELECT
    t1.room_id,
    t1.user_type,
    -- 性别
    MAX(CASE WHEN t1.dimension_name = 'gender_male' THEN t1.value END) AS '男',
    MAX(CASE WHEN t1.dimension_name = 'gender_female' THEN t1.value END) AS '女',
    -- 年龄
    MAX(CASE WHEN t1.dimension_name = 'age_18_24' THEN t1.value END) AS '18-24',
    MAX(CASE WHEN t1.dimension_name = 'age_25_30' THEN t1.value END) AS '25-30',
    MAX(CASE WHEN t1.dimension_name = 'age_31_35' THEN t1.value END) AS '31-35',
    MAX(CASE WHEN t1.dimension_name = 'age_36_40' THEN t1.value END) AS '36-40',
    MAX(CASE WHEN t1.dimension_name = 'age_41_45' THEN t1.value END) AS '41-45',
    MAX(CASE WHEN t1.dimension_name = 'age_46_50' THEN t1.value END) AS '46-50',
    MAX(CASE WHEN t1.dimension_name = 'age_50_plus' THEN t1.value END) AS '50+',
    -- 地域
    MAX(CASE WHEN t1.dimension_name = 'region_henan' THEN t1.value END) AS '河南',
    MAX(CASE WHEN t1.dimension_name = 'region_hebei' THEN t1.value END) AS '河北',
    MAX(CASE WHEN t1.dimension_name = 'region_guangdong' THEN t1.value END) AS '广东',
    MAX(CASE WHEN t1.dimension_name = 'region_shandong' THEN t1.value END) AS '山东',
    MAX(CASE WHEN t1.dimension_name = 'region_jiangsu' THEN t1.value END) AS '江苏',
    -- 策略人群
    MAX(CASE WHEN t1.dimension_name = 'strategy_youth_town' THEN t1.value END) AS '小镇青年',
    MAX(CASE WHEN t1.dimension_name = 'strategy_elder_town' THEN t1.value END) AS '小镇中老年',
    MAX(CASE WHEN t1.dimension_name = 'strategy_zera' THEN t1.value END) AS 'z时代',
    MAX(CASE WHEN t1.dimension_name = 'strategy_elegant_mom' THEN t1.value END) AS '精致妈妈',
    MAX(CASE WHEN t1.dimension_name = 'strategy_new_white' THEN t1.value END) AS '新锐白领',
    MAX(CASE WHEN t1.dimension_name = 'strategy_senior_middle' THEN t1.value END) AS '资深中产',
    MAX(CASE WHEN t1.dimension_name = 'strategy_urban_blue' THEN t1.value END) AS '都市蓝领',
    MAX(CASE WHEN t1.dimension_name = 'strategy_urban_silver' THEN t1.value END) AS '都市银发'
FROM portrait_info t1
GROUP BY t1.room_id, t1.user_type
ORDER BY t1.room_id, t1.user_type;


-- =====================================================
-- 4. 分开查询：看播用户(watch) 和 购买用户(pay)
-- =====================================================

-- 4.1 看播用户画像（user_type = 'watch'）
SELECT
    room_id AS '直播间ID',
    '看播用户画像' AS '用户类型',
    MAX(CASE WHEN dimension_name = 'gender_male' THEN value END) AS '男',
    MAX(CASE WHEN dimension_name = 'gender_female' THEN value END) AS '女',
    MAX(CASE WHEN dimension_name = 'age_18_24' THEN value END) AS '18-24',
    MAX(CASE WHEN dimension_name = 'age_25_30' THEN value END) AS '25-30',
    MAX(CASE WHEN dimension_name = 'age_31_35' THEN value END) AS '31-35',
    MAX(CASE WHEN dimension_name = 'age_36_40' THEN value END) AS '36-40',
    MAX(CASE WHEN dimension_name = 'age_41_45' THEN value END) AS '41-45',
    MAX(CASE WHEN dimension_name = 'age_46_50' THEN value END) AS '46-50',
    MAX(CASE WHEN dimension_name = 'age_50_plus' THEN value END) AS '50+',
    MAX(CASE WHEN dimension_name = 'region_henan' THEN value END) AS '河南',
    MAX(CASE WHEN dimension_name = 'region_hebei' THEN value END) AS '河北',
    MAX(CASE WHEN dimension_name = 'region_guangdong' THEN value END) AS '广东',
    MAX(CASE WHEN dimension_name = 'region_shandong' THEN value END) AS '山东',
    MAX(CASE WHEN dimension_name = 'region_jiangsu' THEN value END) AS '江苏',
    MAX(CASE WHEN dimension_name = 'strategy_youth_town' THEN value END) AS '小镇青年',
    MAX(CASE WHEN dimension_name = 'strategy_elder_town' THEN value END) AS '小镇中老年',
    MAX(CASE WHEN dimension_name = 'strategy_zera' THEN value END) AS 'z时代',
    MAX(CASE WHEN dimension_name = 'strategy_elegant_mom' THEN value END) AS '精致妈妈',
    MAX(CASE WHEN dimension_name = 'strategy_new_white' THEN value END) AS '新锐白领',
    MAX(CASE WHEN dimension_name = 'strategy_senior_middle' THEN value END) AS '资深中产',
    MAX(CASE WHEN dimension_name = 'strategy_urban_blue' THEN value END) AS '都市蓝领',
    MAX(CASE WHEN dimension_name = 'strategy_urban_silver' THEN value END) AS '都市银发'
FROM portrait_info
WHERE user_type = 'watch'
GROUP BY room_id;


-- 4.2 购买核心用户画像（user_type = 'pay'）
SELECT
    room_id AS '直播间ID',
    '购买核心用户画像' AS '用户类型',
    MAX(CASE WHEN dimension_name = 'gender_male' THEN value END) AS '男',
    MAX(CASE WHEN dimension_name = 'gender_female' THEN value END) AS '女',
    MAX(CASE WHEN dimension_name = 'age_18_24' THEN value END) AS '18-24',
    MAX(CASE WHEN dimension_name = 'age_25_30' THEN value END) AS '25-30',
    MAX(CASE WHEN dimension_name = 'age_31_35' THEN value END) AS '31-35',
    MAX(CASE WHEN dimension_name = 'age_36_40' THEN value END) AS '36-40',
    MAX(CASE WHEN dimension_name = 'age_41_45' THEN value END) AS '41-45',
    MAX(CASE WHEN dimension_name = 'age_46_50' THEN value END) AS '46-50',
    MAX(CASE WHEN dimension_name = 'age_50_plus' THEN value END) AS '50+',
    MAX(CASE WHEN dimension_name = 'region_henan' THEN value END) AS '河南',
    MAX(CASE WHEN dimension_name = 'region_hebei' THEN value END) AS '河北',
    MAX(CASE WHEN dimension_name = 'region_guangdong' THEN value END) AS '广东',
    MAX(CASE WHEN dimension_name = 'region_shandong' THEN value END) AS '山东',
    MAX(CASE WHEN dimension_name = 'region_jiangsu' THEN value END) AS '江苏',
    MAX(CASE WHEN dimension_name = 'strategy_youth_town' THEN value END) AS '小镇青年',
    MAX(CASE WHEN dimension_name = 'strategy_elder_town' THEN value END) AS '小镇中老年',
    MAX(CASE WHEN dimension_name = 'strategy_zera' THEN value END) AS 'z时代',
    MAX(CASE WHEN dimension_name = 'strategy_elegant_mom' THEN value END) AS '精致妈妈',
    MAX(CASE WHEN dimension_name = 'strategy_new_white' THEN value END) AS '新锐白领',
    MAX(CASE WHEN dimension_name = 'strategy_senior_middle' THEN value END) AS '资深中产',
    MAX(CASE WHEN dimension_name = 'strategy_urban_blue' THEN value END) AS '都市蓝领',
    MAX(CASE WHEN dimension_name = 'strategy_urban_silver' THEN value END) AS '都市银发'
FROM portrait_info
WHERE user_type = 'pay'
GROUP BY room_id;
