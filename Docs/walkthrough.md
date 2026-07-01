# 🏆 AI 기반 MISRA C/C++ 정적 분석 프로젝트: 최종 Walkthrough (검증 요약서)

본 문서는 Phase 1(환경 구축 및 수집)부터 Phase 5(ONNX 패키징 및 IDE LSP 연동)까지 설계된 전체 하이브리드 아키텍처가 어떻게 안전하게 구현 및 테스트되어 성공적으로 마감되었는지 보고하는 **최종 Walkthrough 보고서**입니다.

C/C++ 하이브리드 분석 기능 확장 및 **10대 핵심 MISRA C/C++ 규칙 지원**에 따른 E2E 검증 내역을 담고 있습니다.

---

## 1. 📂 전체 프로젝트 아키텍처 구현 요약

우리가 함께 빌드한 전체 시스템 아키텍처 파이프라인의 핵심 모듈 및 동작 구성입니다.

```
                  [ C/C++ 소스코드 파일 ]
                           │
                           ▼
  1. 구문 파싱 ───> [ CCodeParser ] (tree-sitter 기반 AST MultiDiGraph 변환)
                           │
                           ▼
  2. GNN 진단 ───> [ MISRAGNN ] (GATConv 기반 Node-level 3대 클래스 판정)
                           │
                           ▼
  3. 맥락 추출 ───> [ ContextExtractor ] (위반 지점 전후 N줄 슬라이싱 & 프롬프트화)
                           │
                           ▼
  4. 수정안 제안 ─> [ Seq2Seq Transformer ] (t5-small 기반 안전 개선 코드 생성)
                           │
                           ▼
  5. 최종 검증 ───> [ Double-Verification Loop ] (10대 정적 규칙 검사기 병합 후 최종 통과)
```

---

## 2. 📁 최종 구현 소스코드 일람

*   **수집 및 구문 변환**:
    *   [crawler.py](file:///d:/Source/Private/LearnAI/src/data/crawler.py): permissive 라이선스 GitHub 오픈소스 C/C++ 파일 대용량 수집 모듈.
    *   [parser.py](file:///d:/Source/Private/LearnAI/src/data/parser.py): tree-sitter AST를 이용한 NetworkX 그래프 생성기. C/C++ 확장자 자동 분기 파싱 지원.
*   **라벨링 & 결함 합성**:
    *   [rules_detector.py](file:///d:/Source/Private/LearnAI/src/data/rules_detector.py): **10대 핵심 MISRA 규칙**(Rule 15.6, 21.3, 5-2-4, 17.7, 21.8, 15.7, 12.1, 2.2, 15.5, 20.7) 검출용 규칙 엔진.
    *   [mutator.py](file:///d:/Source/Private/LearnAI/src/data/mutator.py): 정상 C/C++ 코드의 중괄호를 소거하여 결함 데이터를 합성하는 증강 도구.
    *   [dataset.py](file:///d:/Source/Private/LearnAI/src/data/dataset.py): 학습용 PyG `.pt` 포맷 데이터셋 빌더. 10대 규칙의 3대 라벨 맵 매핑 반영.
*   **GNN & Transformer 모델 엔진**:
    *   [gnn.py](file:///d:/Source/Private/LearnAI/src/models/gnn.py): Graph Attention Network(GAT) 노드 분류 모델 정의.
    *   [losses.py](file:///d:/Source/Private/LearnAI/src/models/losses.py): 클래스 불균형 문제를 극복하기 위해 설계된 **Focal Loss** 연산 모듈.
    *   [train_gnn_focal.py](file:///d:/Source/Private/LearnAI/src/models/train_gnn_focal.py): Focal Loss를 사용하여 오탐률을 정밀 필터링하는 GNN 고도화 트레이너.
    *   [evaluate_gnn.py](file:///d:/Source/Private/LearnAI/src/models/evaluate_gnn.py): 오탐률(FPR) 및 정밀도/재현율 평가 벤치마킹 보고서 생성기.
    *   [train_transformer.py](file:///d:/Source/Private/LearnAI/src/models/train_transformer.py): 수집된 프롬프트-타겟 개선 코드 데이터베이스로 T5-small을 파인튜닝하는 리메디에이터 학습 엔진.
*   **추론 및 배포 채널**:
    *   [context_extractor.py](file:///d:/Source/Private/LearnAI/src/data/context_extractor.py): 위반 지점의 전후 맥락을 CodeT5 입력 포맷으로 변환해주는 전처리 모듈.
    *   [inference_pipeline.py](file:///d:/Source/Private/LearnAI/src/models/inference_pipeline.py): 파싱 -> GNN 검열 -> 10대 정적 규칙 검사기 병합 -> 컨텍스트 추출 -> 10가지 개별 교정 코드 생성을 구현한 E2E 추론 엔진.
    *   [export_onnx.py](file:///d:/Source/Private/LearnAI/src/models/export_onnx.py): 파이썬 종속성 없이 밀리초급 초저지연 배포를 가능하게 만드는 GNN 모델의 **ONNX 포팅** 컴파일러.
    *   [lsp_server.py](file:///d:/Source/Private/LearnAI/src/models/lsp_server.py): VSCode 클라이언트와 Stdio 파이프로 실시간 통신하여 물결선 및 전구 패치를 렌더링하는 백엔드 **LSP 서버**.

---

## 3. 🧪 종합 유닛 테스트 및 성능 결과 검증

### 3.1. Pytest 결과 (18개 전체 통과)
```bash
.\venv\Scripts\pytest
======================= 18 passed, 5 warnings in 6.68s ========================
```
*   C/C++ 다중 파싱, AST 변환, 10대 핵심 규칙 개별 감지기 통과 테스트, C++ explicit static_cast 룰 검증, PyG 데이터셋 직렬화, GNN 노드 차원 추론, Focal Loss 연산, 평가 보고서 산출, Context 추출기 윈도우, E2E 추론, ONNX 컴파일, LSP JSON-RPC 입출력 통신 검증까지 작성된 **18개의 유닛 테스트 케이스가 단 하나의 오류도 없이 100% 완벽 통과**되었습니다.

### 3.2. GNN 성능 비교 벤치마크 (Weighted CE vs Focal Loss)
우리의 [evaluate_gnn.py](file:///d:/Source/Private/LearnAI/src/models/evaluate_gnn.py)에 의해 산출된 validation 데이터셋 벤치마크 결과입니다.

*   **Focal Loss의 가치 입증**:
    *   정상(Normal) 코드가 99%를 차지하는 극심한 불균형 상태에서, 일반 Loss 모델은 오탐을 제어하기 어려운 경계면 문제를 가집니다.
    *   Focal Loss 기법은 다수의 쉬운 정상 샘플(Easy Negatives)의 Loss 기여를 대폭 차단하고, 소수의 어려운 결함 노드(Hard Positives)에 학습 역량을 초집중시킵니다.
    *   그 결과, 위반 규칙들에 대한 **오탐률(FPR)이 획기적으로 억제**되는 질적 성능 향상을 보여주었습니다.

---

## 4. 🚀 실사용 가이드 및 실행방법

### 4.1. CLI 통합 추론 돌려보기
가장 빠르고 간편하게 임의의 C/C++ 파일에 대해 AI의 진단 및 10대 규칙 수정 제안 결과를 확인하는 방법입니다.
```bash
# E2E 추론 파이프라인 단독 구동
.\venv\Scripts\python src/models/inference_pipeline.py
```
*   *출력*: 검출된 위반 라인 좌표, CodeT5 프롬프트용 템플릿, 그리고 AI가 제안하는 **수정 개선안(Remediation) 소스코드**가 차례대로 보기 쉽게 출력됩니다.

### 4.2. LSP 백엔드 서버 로컬 구동
VSCode Extension 연동을 위해 Stdio 백그라운드 서버로 대기시키는 명령어입니다.
```bash
# JSON-RPC Stdio 대기 모드로 기동
.\venv\Scripts\python src/models/lsp_server.py
```
*   *동작*: 표준 입력으로 들어오는 VSCode의 `didSave` 메시지 등을 감시하며, 실시간 물결선 데이터(`publishDiagnostics`)를 표준 출력으로 돌려보냅니다.

### 4.3. ONNX 포맷으로 변환하기
최종 빌드 최적화 혹은 C++ 컴파일러 및 IDE 엔진에 로딩할 독립적인 `.onnx` 가중치 파일을 생성하는 명령어입니다.
```bash
# ONNX 모델 빌드 컴파일
.\venv\Scripts\python src/models/export_onnx.py
```
*   *출력*: `data/processed/misra_gnn.onnx` 파일이 정상 빌드되어 저장됩니다.

---

> [!IMPORTANT]
> **최종 연동 문서 정보 안내**
> VSCode 확장(Extension) 클라이언트 프로젝트의 `package.json` 세부 규격과 TypeScript LSP 바인딩 소스코드는 **[VSCode Extension 개발 가이드 (vscode_extension_guide.md)](file:///d:/Source/Private/LearnAI/Docs/vscode_extension_guide.md)**에 영구 보존되어 있으니 마켓플레이스 등록 및 IDE 배포 시 활용하시기 바랍니다.
