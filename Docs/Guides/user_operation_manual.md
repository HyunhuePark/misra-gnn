# 📑 AI 기반 MISRA C/C++ 분석 시스템 운용 및 실사용 매뉴얼 (User Operation Manual)

본 문서는 개발자 및 사용자가 본 프로젝트의 전체 분석 엔진 파이프라인(데이터 크롤링, 가공, GNN/Transformer 훈련, ONNX 가속, LSP 연동)을 로컬 환경에서 **단계별로 완벽하게 구동하고 검증할 수 있도록 정리한 통합 사용설명서**입니다.

---

## 1. ⚙️ 초기 환경 셋업 (Environment Setup)

프로젝트를 실행하기 전, 종속성 패키지들과 tree-sitter 언어 바인딩을 격리 환경에 설치합니다.

```bash
# 1. 프로젝트 루트 폴더로 이동 (Powershell / CMD)
cd d:\Source\Private\LearnAI

# 2. 파이썬 가상환경 생성 (최초 1회)
python -m venv venv

# 3. 가상환경 활성화
# Windows Powershell의 경우:
.\venv\Scripts\Activate.ps1
# Windows CMD의 경우:
.\venv\Scripts\activate.bat

# 4. 필수 의존성 패키지 일괄 설치
pip install -r requirements.txt
```

---

## 2. 🗂️ 1단계: 데이터 수집 및 데이터셋 빌드

### 2.1. 오픈소스 C/C++ 소스코드 크롤링
GitHub에서 permissive 라이선스를 가진 원본 소스들을 수집합니다.
```bash
python src/data/crawler.py
```
*   *동작*: `data/raw/` 디렉토리에 오픈소스 소스코드들이 수집되어 보존됩니다.

### 2.2. 결합 주입 및 데이터 가공 (PyG Dataset 빌드)
수집된 코드를 tree-sitter로 파싱하고 중괄호를 제거해 결함 데이터를 합성한 뒤, 10대 규칙 진단 라벨을 주입한 PyTorch Geometric 텐서 파일들을 직렬화합니다.
```bash
python src/data/dataset.py
```
*   *결과*: `data/processed/` 디렉토리에 `type_vocab.json` 단어장과 학습용 텐서 파일들(`*.pt`)이 생성됩니다.

---

## 3. 🧠 2단계: AI 모델 훈련 및 성능 평가

### 3.1. GNN 오탐 방지 Focal Loss 모델 학습
정상과 결함 노드 간의 극심한 클래스 불균형을 극복하기 위해 Focal Loss 수학 가중치를 주입한 GNN 모델을 훈련시킵니다.
```bash
python src/models/train_gnn_focal.py
```
*   *결과*: `data/processed/misra_gnn_focal.pth` 에 훈련된 어텐션(GAT) 가중치 행렬이 보존됩니다.

### 3.2. 오탐률(FPR) 및 정밀도/재현율 평가 보고서 산출
학습 완료된 모델의 검증 셋 벤치마크 데이터를 추출하여 Weighted CE 방식과 Focal Loss 방식 간의 질적 지표를 리포팅합니다.
```bash
python src/models/evaluate_gnn.py
```
*   *결과*: `data/processed/gnn_evaluation_report.json` 바이너리 지표 보고서가 출력됩니다.

### 3.3. CodeT5 Remediation (해결사 트랜스포머) 파인튜닝
위반 코드가 유입되었을 때 알맞은 리팩토링된 안전 코드를 재생성하도록 Seq2Seq T5 트랜스포머를 훈련시킵니다.
```bash
python src/models/train_transformer.py
```
*   *결과*: `data/processed/codet5_misra_remediator/` 폴더 내에 해결사 모델의 가중치 패키지가 빌드됩니다.

---

## 4. 🔍 3단계: 하이브리드 E2E 정적 분석 스캔 (CLI)

GNN 노드 추론, 10대 규칙 기반 정적 검출, 그리고 T5 해결사 코드 생성 기능을 하나로 묶어 임의의 C/C++ 소스코드를 즉시 진단하고 해결사를 호출하는 단독 CLI 명령어입니다.

```bash
# E2E 하이브리드 분석 통합 추론 가동
python src/models/inference_pipeline.py
```
*   *출력 예시*:
    ```text
    🔍 'tests/sample_codes/test_cpp_rules.cpp' 에 대한 AI 하이브리드 파이프라인 E2E 스캔 시작...
    
    ✅ 분석 완료! 최종 위반 탐지 및 교정 대상: 8건
    
    👉 [위반 1] 23라인 | 위반 규칙: Rule 5-2-4 (cast_expression)
       위반 검출 코드: int integer_val = (int)value;
       --- 🤖 AI 추천 개선 패치 코드 (Remediation Proposal) ---
       // [AI Remediation Proposal for Rule 5-2-4]
       // Banned C-style cast: 'int integer_val = (int)value;'
       // Suggestion: Use C++ explicit cast (e.g., static_cast<type>(val)).
    ```

---

## 5. 🚀 4단계: 배포 모델 컴파일 및 IDE 연동

### 5.1. 초저지연 배포를 위한 GNN 모델 ONNX 변환
파이썬 의존성 및 GPU 없이 C++ 환경이나 IDE에 즉시 이식 가능하도록 GNN 모델을 ONNX 형식으로 컴파일합니다.
```bash
python src/models/export_onnx.py
```
*   *결과*: `data/processed/misra_gnn.onnx` 파일이 정상 빌드되어 저장됩니다.

### 5.2. VSCode Extension용 LSP(Language Server) 백엔드 기동
VSCode 클라이언트의 진단 요청을 Stdio 입출력 파이프 스트림으로 전달받아 실시간 물결선 데이터(PublishDiagnostics)를 반환하는 백엔드 서버를 띄워 대기시킵니다.
```bash
python src/models/lsp_server.py
```
*   *동작*: Stdio 입력을 기다리는 백그라운드 대기 모드로 진입하며, VSCode Extension TypeScript 코드와 바인딩되어 실시간 IDE 정적 진단 툴체인 역할을 수행합니다.

---

## 📓 5단계: 주피터 노트북을 통한 비주얼 분석 실습

각 데이터 텐서와 시각적 AST 그래프 변환 관계를 눈으로 확인하며 실습하고자 할 경우 주피터 서버를 기동합니다.

```bash
# 주피터 노트북 서버 구동
jupyter notebook
```
*   *실행 방법*:
    1. 브라우저가 열리면 [AI_Study_Notebook.ipynb](file:///d:/Source/Private/LearnAI/notebooks/AI_Study_Notebook.ipynb) 파일을 더블클릭하여 로드합니다.
    2. 상단 메뉴의 `Cell` -> `Run All`을 선택하거나, 각 셀 단위로 `Shift + Enter`를 눌러 실행합니다.
    3. 어텐션 가중치와 10대 규칙에 노출된 위반 지점들이 **빨간색 노드**로 시각화되어 렌더링되는 segement 그래프를 감상하실 수 있습니다.
