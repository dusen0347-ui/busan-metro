import streamlit as st
import pandas as pd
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

# --- 한글 깨짐 방지 안전 장치 (Malgun Gothic이 없을 때를 대비한 예외 처리) ---
# 시스템 환경에 있는 사용 가능한 한글 폰트를 자동으로 매핑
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
    # 한글 폰트를 전혀 찾을 수 없는 리눅스 배포용 간이 폰트 백업 설정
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
    st.header(f
