import streamlit as st
import pandas as pd
import plotly.express as px
import re

def chinese_to_arabic(chinese_num):
    chinese_nums = {
        '零': 0, '一': 1, '二': 2, '三': 3, '四': 4,
        '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
        '两': 2,
        '壹': 1, '贰': 2, '叁': 3, '肆': 4, '伍': 5,
        '陆': 6, '柒': 7, '捌': 8, '玖': 9, '〇': 0
    }
    units = {
        '十': 10, '百': 100, '千': 1000,
        '万': 10000, '亿': 100000000,
        '拾': 10, '佰': 100, '仟': 1000,
        '萬': 10000, '億': 100000000
    }
    
    if not chinese_num or not isinstance(chinese_num, str):
        return None
    
    result = 0
    temp = 0
    last_unit = 1
    
    chinese_num = chinese_num.replace('廿', '二十').replace('卅', '三十')
    
    i = 0
    while i < len(chinese_num):
        char = chinese_num[i]
        
        if char in chinese_nums:
            temp = chinese_nums[char]
            if i == len(chinese_num) - 1:
                result += temp
        elif char in units:
            unit = units[char]
            if temp == 0:
                temp = 1
            if unit > last_unit:
                result = (result + temp) * unit
                last_unit = unit
            else:
                result += temp * unit
                last_unit = unit
            temp = 0
        i += 1
    
    if result == 0 and temp > 0:
        result = temp
    
    return result if result > 0 else None

def extract_numeric_value(value, handle_chinese=True):
    if pd.isna(value):
        return None
    
    value_str = str(value).strip()
    
    if value_str == '' or value_str.lower() == 'nan':
        return None
    
    arabic_match = re.search(r'[\d,.]+', value_str)
    has_arabic = arabic_match is not None
    
    chinese_pattern = r'[零一二两三四五六七八九十百千万亿壹贰叁肆伍陆柒捌玖拾佰仟萬億〇]+'
    chinese_match = re.search(chinese_pattern, value_str)
    has_chinese = chinese_match is not None and handle_chinese
    
    result = None
    
    if has_arabic:
        arabic_str = arabic_match.group()
        arabic_str = arabic_str.replace(',', '').replace('，', '')
        try:
            if '.' in arabic_str:
                result = float(arabic_str)
            else:
                result = int(arabic_str)
        except ValueError:
            result = None
    
    if has_chinese and (result is None or not has_arabic):
        chinese_str = chinese_match.group()
        chinese_value = chinese_to_arabic(chinese_str)
        if chinese_value is not None:
            if result is None:
                result = chinese_value
    
    ten_thousand_match = re.search(r'万|w', value_str, re.IGNORECASE)
    hundred_million_match = re.search(r'亿', value_str)
    
    if result is not None:
        if hundred_million_match:
            result = result * 100000000
        elif ten_thousand_match:
            result = result * 10000
    
    return result

def smart_extract_price(value):
    if pd.isna(value):
        return None
    
    value_str = str(value).strip()
    
    value_str = re.sub(r'[¥￥$元价格总价约左右大概差不多上下]', '', value_str)
    value_str = re.sub(r'[\s\u3000\xa0]+', '', value_str)
    
    return extract_numeric_value(value_str)

def smart_extract_area(value):
    if pd.isna(value):
        return None
    
    value_str = str(value).strip()
    
    value_str = re.sub(r'[㎡平方米平米平方面积约左右大概差不多上下]', '', value_str)
    value_str = re.sub(r'[\s\u3000\xa0]+', '', value_str)
    
    result = extract_numeric_value(value_str)
    
    return result

def load_and_clean_data(file_path):
    df = pd.read_csv(file_path, encoding='utf-8')
    
    df_cleaned = df.copy()
    
    df_cleaned['总价_原始'] = df_cleaned['总价']
    df_cleaned['面积_原始'] = df_cleaned['面积']
    
    df_cleaned['总价_清洗后'] = df_cleaned['总价'].apply(smart_extract_price)
    df_cleaned['面积_清洗后'] = df_cleaned['面积'].apply(smart_extract_area)
    
    df_cleaned = df_cleaned.drop_duplicates()
    
    df_cleaned['总价'] = df_cleaned['总价_清洗后']
    df_cleaned['面积'] = df_cleaned['面积_清洗后']
    
    df_cleaned = df_cleaned.dropna(subset=['总价', '面积', '小区名', '朝向', '区县'])
    
    df_cleaned['总价'] = df_cleaned['总价'].astype(float)
    df_cleaned['面积'] = df_cleaned['面积'].astype(float)
    
    df_cleaned['单价'] = (df_cleaned['总价'] / df_cleaned['面积']) * 10000
    df_cleaned['单价'] = df_cleaned['单价'].round(2)
    
    df_cleaned = df_cleaned.reset_index(drop=True)
    
    return df, df_cleaned

st.set_page_config(page_title='二手房数据可视化面板', layout='wide')

st.title('🏠 二手房数据可视化分析面板')

file_path = r'c:\CHEN\训练文件夹\Python-Pandas-Streamlit-\二手房数据.csv'

try:
    df_raw, df_cleaned = load_and_clean_data(file_path)
    
    st.markdown("---")
    st.header("📊 数据概览")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("原始数据条数", f"{len(df_raw)} 条")
    with col2:
        st.metric("清洗后数据条数", f"{len(df_cleaned)} 条")
    with col3:
        st.metric("涉及区县数量", f"{df_cleaned['区县'].nunique()} 个")
    with col4:
        st.metric("小区数量", f"{df_cleaned['小区名'].nunique()} 个")
    
    st.markdown("---")
    st.header("📈 数据可视化分析")
    
    district_avg_price = df_cleaned.groupby('区县')['单价'].mean().sort_values(ascending=False).reset_index()
    district_avg_price['单价'] = district_avg_price['单价'].round(2)
    
    district_count = df_cleaned['区县'].value_counts().reset_index()
    district_count.columns = ['区县', '房源数量']
    
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.subheader("各个区县均价对比")
        fig_bar = px.bar(
            district_avg_price,
            x='区县',
            y='单价',
            color='区县',
            labels={'单价': '均价 (元/㎡)', '区县': '区县'},
            title='各区县二手房均价柱状图',
            text='单价'
        )
        fig_bar.update_layout(showlegend=False)
        st.plotly_chart(fig_bar, use_container_width=True)
    
    with col_chart2:
        st.subheader("各区县房源分布")
        fig_pie = px.pie(
            district_count,
            names='区县',
            values='房源数量',
            title='各区县房源数量分布饼图',
            hole=0.4
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    st.sidebar.header("🎯 购房条件筛选")
    
    min_price = st.sidebar.number_input(
        "最低预算 (万元)",
        min_value=0,
        max_value=1000,
        value=0,
        step=10
    )
    
    max_price = st.sidebar.number_input(
        "最高预算 (万元)",
        min_value=0,
        max_value=1000,
        value=500,
        step=10
    )
    
    min_area = st.sidebar.number_input(
        "最小面积 (㎡)",
        min_value=0,
        max_value=500,
        value=0,
        step=5
    )
    
    max_area = st.sidebar.number_input(
        "最大面积 (㎡)",
        min_value=0,
        max_value=500,
        value=200,
        step=5
    )
    
    orientation = st.sidebar.multiselect(
        "朝向选择",
        options=df_cleaned['朝向'].unique().tolist(),
        default=df_cleaned['朝向'].unique().tolist()
    )
    
    district = st.sidebar.multiselect(
        "区县选择",
        options=df_cleaned['区县'].unique().tolist(),
        default=df_cleaned['区县'].unique().tolist()
    )
    
    filtered_df = df_cleaned[
        (df_cleaned['总价'] >= min_price) &
        (df_cleaned['总价'] <= max_price) &
        (df_cleaned['面积'] >= min_area) &
        (df_cleaned['面积'] <= max_area) &
        (df_cleaned['朝向'].isin(orientation)) &
        (df_cleaned['区县'].isin(district))
    ]
    
    st.markdown("---")
    st.header("🏡 符合条件的候选房源")
    
    st.metric("符合条件的房源数量", f"{len(filtered_df)} 套")
    
    if len(filtered_df) > 0:
        display_df = filtered_df.copy()
        display_df = display_df[['区县', '小区名', '面积', '朝向', '总价', '单价']]
        display_df.columns = ['区县', '小区名', '面积(㎡)', '朝向', '总价(万元)', '单价(元/㎡)']
        display_df = display_df.sort_values(by='总价(万元)', ascending=True)
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )
        
        if len(filtered_df) > 1:
            st.markdown("---")
            st.subheader("📊 筛选结果分析")
            
            col_analysis1, col_analysis2 = st.columns(2)
            
            with col_analysis1:
                avg_price_filtered = filtered_df['总价'].mean()
                avg_area_filtered = filtered_df['面积'].mean()
                st.metric("筛选房源平均总价", f"{avg_price_filtered:.2f} 万元")
                st.metric("筛选房源平均面积", f"{avg_area_filtered:.2f} ㎡")
            
            with col_analysis2:
                min_price_filtered = filtered_df['总价'].min()
                max_price_filtered = filtered_df['总价'].max()
                st.metric("筛选房源最低总价", f"{min_price_filtered:.2f} 万元")
                st.metric("筛选房源最高总价", f"{max_price_filtered:.2f} 万元")
            
            st.subheader("筛选房源面积与总价关系")
            fig_scatter = px.scatter(
                filtered_df,
                x='面积',
                y='总价',
                color='区县',
                size='单价',
                hover_name='小区名',
                hover_data=['朝向', '单价'],
                labels={'面积': '面积 (㎡)', '总价': '总价 (万元)', '区县': '区县'},
                title='筛选房源面积与总价散点图'
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
    else:
        st.warning("没有找到符合条件的房源，请调整筛选条件。")
    
    st.markdown("---")
    st.header("📋 原始数据与清洗后数据对比")
    
    tab1, tab2 = st.tabs(["原始数据", "清洗后数据"])
    
    with tab1:
        st.subheader("原始数据（包含缺失值和重复数据）")
        st.dataframe(df_raw, use_container_width=True)
        st.write(f"数据形状: {df_raw.shape}")
        st.write(f"缺失值统计:")
        st.write(df_raw.isnull().sum())
    
    with tab2:
        st.subheader("清洗后数据（已去除空值和重复值）")
        st.dataframe(df_cleaned, use_container_width=True)
        st.write(f"数据形状: {df_cleaned.shape}")
        st.write(f"缺失值统计:")
        st.write(df_cleaned.isnull().sum())

except Exception as e:
    st.error(f"加载数据时出错: {e}")
    st.info("请确保 CSV 文件路径正确，并且文件格式符合要求。")
