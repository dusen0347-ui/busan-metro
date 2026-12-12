import streamlit as st
import pandas as pd

st.set_page_config(page_title='부산 지하철 무임승차 분석', layout='wide')

st.title('부산 도시철도 무임승차 현황 및 손실 보전 대시보드')
st.write('부산교통공사 승하차·재무 데이터와 통계청 인구 데이터를 바탕으로 역별 현황과 정책 효과를 확인하는 대시보드입니다.')

@st.cache_data
def load_data():
    yearly = pd.read_excel('busan_data.xlsx', sheet_name='yearly')
    stations = pd.read_excel('busan_data.xlsx', sheet_name='stations')
    pop = pd.read_excel('busan_data.xlsx', sheet_name='pop')
    forecast = pd.read_excel('busan_data.xlsx', sheet_name='forecast')
    return yearly, stations, pop, forecast

yearly, stations, pop, forecast = load_data()

# 사이드바 필터
st.sidebar.header('조건 설정')
cluster_option = st.sidebar.selectbox(
    '역 군집을 선택하세요',
    options=['전체', '대형 역', '일반 역', '무임 집중 역']
)

target_age = st.sidebar.slider('기준 연령 상향 (세)', 66, 75, 70)
small_fee = st.sidebar.slider('65세 이상 소액 요금 (원)', 0, 1000, 500, step=100)

if cluster_option == '전체':
    filtered_df = stations
else:
    filtered_df = stations[stations['군집이름'] == cluster_option]

# 1. 역별 군집 KPI
st.subheader('1. 선택 군집 요약')
col1, col2, col3 = st.columns(3)
col1.metric('역 개수', f"{len(filtered_df)}개")
col2.metric('평균 무임비율', f"{filtered_df['무임비율'].mean():.2f}%")
col3.metric('월평균 승차인원', f"{filtered_df['월평균승차인원'].mean():,.0f}명")

# 데이터 미리보기 & 막대그래프
st.dataframe(
    filtered_df.sort_values('무임비율', ascending=False).reset_index(drop=True)
)

st.subheader('무임비율 상위 10개 역 (%)')
top10 = filtered_df.sort_values('무임비율', ascending=False).head(10).set_index('역명')['무임비율']
st.bar_chart(top10)

# 2. 손실 보전 시뮬레이션 (2025년 무임비용 1,854억, 무임승차 111,412천명, 노인비중 80%, 이탈률 20% 가정)
st.subheader('2. 무임 손실(1,854억 원) 보전 시뮬레이션')
st.write('노인 비중 80%, 유료 전환 시 이탈률 20%를 가정한 계산 결과입니다.')

free_cost_2025 = 1854
free_rides_2025 = 111412 * 1000
elderly_ratio = 0.8
churn_rate = 0.2

# 연령 상향 계산
age_ratio = pop[pop['나이'] < target_age]['인구비중'].sum() / 100
age_rev = free_cost_2025 * elderly_ratio * age_ratio * (1 - churn_rate)
age_cov = (age_rev / free_cost_2025) * 100

# 소액 요금 계산
fee_rev = (free_rides_2025 * elderly_ratio * (1 - churn_rate) * small_fee) / 1e8
fee_cov = (fee_rev / free_cost_2025) * 100

s1, s2 = st.columns(2)
s1.metric(f'기준 {target_age}세 상향 시 추가수입', f'{age_rev:.1f}억 원', f'보전율 {age_cov:.1f}%')
s2.metric(f'소액 요금 {small_fee}원 부과 시 추가수입', f'{fee_rev:.1f}억 원', f'보전율 {fee_cov:.1f}%')

# 3. 연도별 추이 & 2040 장래추계
st.subheader('3. 연도별 영업손실 및 무임비용 추이 (억 원)')
yearly_chart = yearly.copy()
yearly_chart['연도'] = yearly_chart['연도'].astype(str)
st.line_chart(yearly_chart.set_index('연도')[['영업손실', '무임비용']])

st.subheader('4. 2026~2040년 예상 무임비용 비교 (억 원)')
forecast_chart = forecast.copy()
forecast_chart['연도'] = forecast_chart['연도'].astype(str)
st.line_chart(forecast_chart.set_index('연도')[['65세유지_무임비용', '70세상향_무임비용']])
