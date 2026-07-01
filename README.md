# AI 기반 MISRA C:2012 정적 분석 모델 개발 프로젝트

본 프로젝트는 AST 파싱과 GNN, Transformer 하이브리드 모델을 결합하여 C 소스코드 내 MISRA C:2012 위반 여부를 검출하고 교정 가이드를 제안하는 정적 분석 도구입니다.

---

## 📂 프로젝트 폴더 구조 (Directory Structure)

각 폴더는 목적에 맞는 코드와 데이터만을 보관하여 프로젝트가 투명하게 확장될 수 있도록 합니다.

```
d:/Source/Private/LearnAI/
├── Docs/                               # 프로젝트 기획 및 진행 상황 트래킹 문서
│   ├── [프로젝트 계획서] ... .docx      # 최초 기획안
│   ├── project_detail_plan.md          # 상세 설계 및 룰 분석 계획서
│   └── project_progress_tracker.md     # 진행 상황 관리 대시보드
├── src/                                # 메인 파이프라인 소스코드
│   ├── data/                           # 데이터 수집, 라벨링, 파싱, 변환 모듈
│   │   ├── __init__.py
│   │   ├── crawler.py                  # GitHub 라이선스 필터링 C 코드 수집기
│   │   └── parser.py                   # Tree-sitter C 파서 및 그래프 변환 모듈
│   ├── models/                         # AI 모델 아키텍처 및 학습 모듈
│   │   ├── __init__.py
│   │   ├── gnn.py                      # GNN (RGCN/GAT) 모델 정의
│   │   └── transformer.py              # CodeT5 파인튜닝 및 Seq2Seq 모델 정의
│   └── utils/                          # 전역 유틸리티 함수
│       └── __init__.py
├── tests/                              # 유닛 테스트 및 검증 샘플 코드
│   ├── test_data/                      # 데이터 파이프라인 및 모델 테스트 코드
│   └── sample_codes/                   # MISRA 10대 룰 위반/준수 예시 C 코드 파일들
├── data/                               # 학습/평가용 데이터 저장소 (Git 제외 권장)
│   ├── raw/                            # 크롤링 또는 합성된 원본 C 소스코드 파일
│   └── processed/                      # 그래프 형태로 가공된 모델 학습용 PyG Dataset 파일
├── requirements.txt                    # 파이썬 가상환경 의존성 라이브러리 목록
└── README.md                           # 프로젝트 구조 및 가이드 (본 문서)
```

---

## 🛠️ 폴더별 상세 역할 정의

### 1. `Docs/`
*   **역할**: 프로젝트 마스터 플랜, 기능 명세, 일정 관리 및 진행 상황(Progress) 트래커 등 문서 리소스 관리.
*   **목적**: 개발 방향성 보존 및 기획 동기화.

### 2. `src/`
*   **역할**: 모델 학습 및 추론에 사용되는 실행 소스코드 관리.
*   *   `src/data/`: 원본 C 소스코드 파일에서 구문 구조(AST), 제어 흐름(CFG), 데이터 흐름(DFG) 정보를 담은 그래프 포맷으로 전처리하는 역할.
    *   `src/models/`: 구조 위반을 식별하는 GNN 모델과 해결안을 도출하는 Transformer 모델의 설계 구현.

### 3. `tests/`
*   **역할**: 기능 단위별 안정성 검증을 위한 테스트 코드 및 타겟 C 코드 보관.
*   *   `tests/sample_codes/`: 10대 룰별로 실제로 위반된 코드와 수정된 올바른 코드를 C 파일로 직접 작성하여 검증 벤치마크로 삼음.

### 4. `data/`
*   **역할**: 학습에 활용되는 코드 데이터 저장.
*   *   `data/raw/`: 수집된 C 소스 파일 원본.
    *   `data/processed/`: PyTorch Geometric 모델이 즉시 로드할 수 있도록 전처리된 그래프 객체(`.pt`).

---

## 🚀 빠른 시작 가이드 (Quick Start)

1.  **가상환경 구성**:
    ```bash
    python -m venv venv
    .\venv\Scripts\activate
    ```
2.  **의존성 설치**:
    ```bash
    pip install -r requirements.txt
    ```
