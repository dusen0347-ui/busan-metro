import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# 1. 파일 이름 정의
EXCEL_FILE = "busan_data.xlsx"

# 데이터 로드 캐싱
@st.cache_data
def load_dashboard_data():
    try:
        yearly = pd.read_excel(EXCEL_FILE, sheet_name='yearly')
        stations = pd.read_excel(EXCEL_FILE, sheet_name='stations')
        pop = pd.read_excel(EXCEL_FILE, sheet_name='pop')
        forecast = pd.read_excel(EXCEL_FILE, sheet_name='forecast')
        return yearly, stations, pop, forecast
    except Exception as e:
        st.error(f"엑셀 데이터를 불러오는 중 오류가 발생했습니다. 파일이 같은 경로에 있는지 확인해 주세요: {e}")
        return None, None, None, None

yearly, stations, pop, forecast = load_dashboard_data()

# --- 한글 깨짐 방지 안전 장치 ---
available_fonts = [f.name for f in fm.fontManager.ttflist]
font_candidates = ['Malgun Gothic', 'NanumBarunGothic', 'NanumGothic', 'AppleGothic', 'JejuGothic', 'UnDotum']

selected_font = None
for font in font_candidates:
    if font in available_fonts:
        selected_font = font
        break

if selected_font:
    plt.rc('font', family=selected_font)
else:
    plt.rcParams['font.family'] = 'sans-serif'

plt.rcParams['axes.unicode_minus'] = False

if yearly is not None:
    st.title("🚇 부산 도시철도 무임승차 손실분석 대시보드")
    st.write("부산 지하철 무임승차 현황을 파악하고 정책 보완에 따른 재정 시뮬레이션을 수행합니다.")

    # ================= 사이드바 =================
    st.sidebar.header("⚙️ 대시보드 컨트롤 패널")

    # 1) 역 군집 필터
    cluster_list = ["전체"] + list(stations['군집이름'].unique())
    selected_cluster = st.sidebar.selectbox("역 군집 분류 선택", cluster_list)

    # 2) 시뮬레이션 설정 슬라이더
    st.sidebar.markdown("---")
    st.sidebar.subheader("🛠️ 무임 개편 시뮬레이션")
    selected_age = st.sidebar.slider("기준 나이 상향 (세)", min_value=66, max_value=75, value=70, step=1)
    selected_fare = st.sidebar.slider("소액 요금 설정 (원)", min_value=0, max_value=1000, value=500, step=100)

    # ================= 메인 본문 =================
    st.header(f"📊 {selected_cluster} 역 현황 분석")
    
    # 데이터 필터링 적용
    if selected_cluster == "전체":
        df_filtered_stations = stations
    else:
        df_filtered_stations = stations[stations['군집이름'] == selected_cluster]
        
    # KPI 주요 지표
    kpi1, kpi2, kpi3 = st.columns(3)
    with kpi1:
        st.metric("해당 역 개수", f"{len(df_filtered_stations)}개")
    with kpi2:
        st.metric("평균 무임비율", f"{df_filtered_stations['무임비율'].mean():.1f}%")
    with kpi3:
        st.metric("평균 월승차인원", f"{df_filtered_stations['월평균승차인원'].mean():,.0f}명")

    # 데이터 테이블 표시
    st.subheader("🚉 필터링된 역 세부 목록")
    st.dataframe(df_filtered_stations, use_container_width=True)

    # 무임비율 상위 10개 역 차트
    st.subheader("🔝 무임비율 상위 10개 역")
    top10_stations = df_filtered_stations.sort_values(by='무임비율', ascending=False).head(10)
    
    top10_chart_data = top10_stations.set_index('역명')[['무임비율']]
    st.bar_chart(top10_chart_data)

    # ================= 시뮬레이션 =================
    st.markdown("---")
    st.header("💡 정책 도입 시 무임 손실 보전액 추정")
    st.write("**기준 수치**: 2025년 기준 무임승차 111,412,000명, 무임비용 1,854억 원, 1회 무임단가 1,664.09원 가정")
    
    # 1인당 단가 및 2025년 무임승차 정보
    cost_per_person = 1664.09
    total_free_rides_2025 = 111412000
    free_ride_cost_2025 = 1854.0
    
    # 인구 비중을 통한 연령 상향 효과 계산
    pop_indexed = pop.set_index('나이')
    pop_total_pct = pop_indexed['인구비중'] / 100
    
    # 기준나이 미만 노인 인구 비율 합산
    target_ratio = pop_total_pct.loc[65:selected_age - 1].sum()
    
    # 연령 상향 추가수입 계산 (이탈률 20% 적용으로 유임 80% 전환)
    rev_age = (total_free_rides_2025 * target_ratio * 0.8 * cost_per_person) / 1e8
    
    # 소액 요금제 추가수입 계산
    rev_fare = (total_free_rides_2025 * 0.8 * selected_fare) / 1e8
    
    # 합산 지표 산출
    total_rev = rev_age + rev_fare
    coverage_pct = (total_rev / free_ride_cost_2025) * 100
    
    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        st.metric(f"기준연령 상향 효과 ({selected_age}세)", f"{rev_age:.1f} 억원")
    with sc2:
        st.metric(f"소액 요금제 효과 ({selected_fare}원)", f"{rev_fare:.1f} 억원")
    with sc3:
        st.metric("합계 추가수입 (보전율)", f"{total_rev:.1f} 억원 ({coverage_pct:.1f}%)")

    # ================= 과거 추이 및 2040 전망 선그래프 =================
    st.markdown("---")
    st.header("📈 장기 재정 추이 및 예측")
    
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("과거 연도별 영업손실 및 무임비용 추이")
        yearly_chart = yearly.set_index('연도')[['영업손실', '무임비용']]
        st.line_chart(yearly_chart)
        
    with col_right:
        st.subheader("2040년 연령 기준별 장기 전망")
        forecast_chart = forecast.set_index('연도')[['65세유지_무임비용', '70세상향_무임비용']]
        st.line_chart(forecast_chart)
