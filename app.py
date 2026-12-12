import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# 1. 파일 이름 설정
EXCEL_FILE = "busan_data.xlsx"

@st.cache_data
def load_data():
    try:
        # 각 시트별 데이터 읽기
        yearly = pd.read_excel(EXCEL_FILE, sheet_name='yearly')
        stations = pd.read_excel(EXCEL_FILE, sheet_name='stations')
        pop = pd.read_excel(EXCEL_FILE, sheet_name='pop')
        forecast = pd.read_excel(EXCEL_FILE, sheet_name='forecast')
        return yearly, stations, pop, forecast
    except Exception as e:
        st.error(f"데이터 파일을 읽는 도중 오류가 발생했습니다: {e}")
        return None, None, None, None

yearly, stations, pop, forecast = load_data()

# 한글 폰트 깨짐 예방 설정 (기본 폰트 대체)
plt.rc('font', family='Malgun Gothic') # Windows용 기본
plt.rcParams['axes.unicode_minus'] = False

if yearly is not None:
    st.title("🚇 부산 도시철도 무임승차 현황 및 시뮬레이션")
    st.markdown("부산 도시철도의 무임승차 손실 현황을 분석하고, 정책 개편에 따른 재정 보전 효과를 탐색하는 대시보드입니다.")

    # ================= 사이드바 영역 =================
    st.sidebar.header("🔍 조건 필터 및 시뮬레이션 설정")
    
    # 1. 군집 필터
    cluster_options = ["전체"] + list(stations['군집이름'].unique())
    selected_cluster = st.sidebar.selectbox("역 군집 분류 선택", cluster_options)

    # 2. 정책 시뮬레이션 슬라이더
    st.sidebar.markdown("---")
    st.sidebar.subheader("🛠️ 무임 손실 보전 시뮬레이터")
    selected_age = st.sidebar.slider("기준 나이 설정 (세)", min_value=66, max_value=75, value=70, step=1)
    selected_fare = st.sidebar.slider("소액 요금 설정 (원)", min_value=0, max_value=1000, value=500, step=100)

    # ================= 메인 본문 영역 =================
    
    # 역 데이터 필터링
    if selected_cluster == "전체":
        filtered_stations = stations
    else:
        filtered_stations = stations[stations['군집이름'] == selected_cluster]

    st.header(f"📊 {selected_cluster} 역 현황 분석")
    
    # KPI 지표 표시
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("역 개수", f"{len(filtered_stations)}개")
    with col2:
        st.metric("평균 무임비율", f"{filtered_stations['무임비율'].mean():.1f}%")
    with col3:
        st.metric("평균 월평균승차인원", f"{filtered_stations['월평균승차인원'].mean():,.0f}명")

    # 필터링된 역 테이블
    st.subheader("🚉 필터링된 지하철역 상세 목록")
    st.dataframe(filtered_stations, use_container_width=True)

    # 무임비율 상위 10개 역 시각화
    st.subheader("🔝 무임비율 상위 10개 역 분포")
    top10_stations = filtered_stations.sort_values(by='무임비율', ascending=False).head(10)
    
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(top10_stations['역명'], top10_stations['무임비율'], color='dodgerblue', edgecolor='k', alpha=0.8)
    ax.set_ylabel("무임비율 (%)")
    ax.set_xticklabels(top10_stations['역명'], rotation=45, ha='right')
    ax.grid(axis='y', linestyle=':', alpha=0.6)
    st.pyplot(fig)

    # ================= 시뮬레이션 결과 계산 영역 =================
    st.markdown("---")
    st.header("💡 정책 도입 시 보전 효과 시뮬레이션")
    st.markdown("**기본 가정**: 2025년 기준 총 무임비용 **1,854억 원** (고령인구 무임이용 비중 80%, 일반 요금 환원 시 이탈률 20% 적용)")
    
    # 상수 정의
    total_free_rides_2025 = 111412000  # 명
    cost_per_person = 1664.09         # 원
    free_ride_cost_2025 = 1854.0      # 억원

    # 나이 상향에 따른 추가 수입 계산
    # 연령 분포는 pop 데이터 활용
    pop_65_plus = pop.copy()
    pop_65_plus['비중'] = pop_65_plus['인구비중'] / 100
    pop_65_plus = pop_65_plus.set_index('나이')
    target_ratio = pop_65_plus.loc[65:selected_age-1, '비중'].sum()
    
    # 연령 상향 효과
    rev_age = (total_free_rides_2025 * target_ratio * 0.8 * cost_per_person) / 1e8  # 억원
    
    # 소액 요금 효과
    rev_fare = (total_free_rides_2025 * 0.8 * selected_fare) / 1e8  # 억원
    
    # 합산 효과
    total_extra_revenue = rev_age + rev_fare
    total_coverage_ratio = (total_extra_revenue / free_ride_cost_2025) * 100

    sim_col1, sim_col2, sim_col3 = st.columns(3)
    with sim_col1:
        st.metric(f"1) 나이 상향 효과 ({selected_age}세 이상)", f"{rev_age:.1f}억 원")
    with sim_col2:
        st.metric(f"2) 소액 요금 효과 ({selected_fare}원 도입)", f"{rev_fare:.1f}억 원")
    with sim_col3:
        st.metric("🔥 총 예상 추가수입 (보전율)", f"{total_extra_revenue:.1f}억 원 ({total_coverage_ratio:.1f}%)")

    # ================= 장기 추세 및 예측 영역 =================
    st.markdown("---")
    st.header("📈 재정 적자 및 미래 무임비용 전망 추세")

    col_plot1, col_plot2 = st.columns(2)
    
    with col_plot1:
        st.subheader("연도별 무임비용 vs 영업손실 추이")
        fig2, ax2 = plt.subplots(figsize=(6, 4.5))
        ax2.plot(yearly['연도'], yearly['영업손실'], marker='o', color='firebrick', label='영업손실 (억원)')
        ax2.plot(yearly['연도'], yearly['무임비용'], marker='s', color='orange', label='무임비용 (억원)')
        ax2.set_xlabel("연도")
        ax2.set_ylabel("금액 (억원)")
        ax2.set_xticks(yearly['연도'])
        ax2.grid(True, linestyle=':', alpha=0.6)
        ax2.legend()
        st.pyplot(fig2)

    with col_plot2:
        st.subheader("2040년 장기 무임비용 예측 전망")
        fig3, ax3 = plt.subplots(figsize=(6, 4.5))
        ax3.plot(forecast['연도'], forecast['65세유지_무임비용'], marker='o', color='navy', label='65세 기준 유지')
        ax3.plot(forecast['연도'], forecast['70세상향_무임비용'], marker='x', color='darkorange', linestyle='--', label='70세 기준 상향')
        ax3.set_xlabel("연도")
        ax3.set_ylabel("예상 무임비용 (억원)")
        ax3.grid(True, linestyle=':', alpha=0.6)
        ax3.legend()
        st.pyplot(fig3)
