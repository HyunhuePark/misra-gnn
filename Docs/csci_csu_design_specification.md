# 📑 AI 기반 MISRA C/C++ 정적 분석기: CSCI / CSU 설계 및 데이터 흐름 명세서

본 문서는 C++ 및 임베디드 시스템 소프트웨어 공학 표준(예: MIL-STD-498, DO-178C)의 **CSCI(Computer Software Configuration Item)** 및 **CSU(Computer Software Unit)** 단위 분류 체계에 맞춰, 본 프로젝트의 AI 구조와 데이터 흐름을 체계적으로 기술한 **시스템 설계 명세서**입니다.

각 CSU를 클릭하면 해당하는 실제 파이썬 소스코드 모듈 파일로 즉시 이동할 수 있도록 클릭 가능한 로컬 링크가 연동되어 있습니다.

---

## 1. 최상위 소프트웨어 구성항목 (CSCI) 분류표

본 프로젝트는 총 **5개의 CSCI**와 하위 **13개의 CSU** 모듈로 구성되어 있습니다.

```
[ learnai-static-analyzer (System) ]
  ├── CSCI-100: 데이터 수집 및 그래프 파싱 서브시스템 (Data Engine)
  │     ├── CSU-110: GitHub 오픈소스 C/C++ 파일 크롤러 (crawler.py)
  │     └── CSU-120: AST 구문 트리 그래프 파서 (parser.py)
  ├── CSCI-200: 결합 규칙 엔진 및 데이터 합성 서브시스템 (Mutation Engine)
  │     ├── CSU-210: MISRA AST 규격 감지기 (rules_detector.py)
  │     ├── CSU-220: 코드 변이 및 결함 주입기 (mutator.py)
  │     └── CSU-230: PyG 텐서 데이터셋 빌더 (dataset.py)
  ├── CSCI-300: 딥러닝 기반 결함 분류 및 최적화 서브시스템 (GNN Engine)
  │     ├── CSU-310: Graph Attention Network GNN 모델 (gnn.py)
  │     ├── CSU-320: 클래스 불균형 개선 Focal Loss 모듈 (losses.py)
  │     ├── CSU-330: GNN 신경망 학습 가중치 빌더 (train_gnn_focal.py)
  │     └── CSU-340: 오탐률/F1 벤치마킹 성능 평가기 (evaluate_gnn.py)
  ├── CSCI-400: 문맥 인지형 교정 코드 생성 서브시스템 (Transformer Engine)
  │     ├── CSU-410: 코드 슬라이싱 기반 컨텍스트 추출기 (context_extractor.py)
  │     └── CSU-420: T5 Seq2Seq 파인튜닝 학습엔진 (train_transformer.py)
  └── CSCI-500: 상용 배포 패키지 및 IDE 통신 서브시스템 (Deployment Engine)
        ├── CSU-510: End-to-End 통합 추론 파이프라인 (inference_pipeline.py)
        ├── CSU-520: GNN 모델 ONNX 가속 컴파일러 (export_onnx.py)
        └── CSU-530: Stdio JSON-RPC Language Server (lsp_server.py)
```

---

## 2. CSCI-100: 데이터 수집 및 그래프 파싱 서브시스템

### 2.1. CSU-110: GitHub 오픈소스 C/C++ 파일 크롤러 ([crawler.py](file:///d:/Source/Private/LearnAI/src/data/crawler.py))
*   **목적**: AI 학습에 적합한 다량의 규격 통과용 C/C++ 원본 코드를 외부 오픈소스 저장소에서 안정적으로 수집.
*   **인터페이스 명세**:
    *   **Input**: GitHub 저장소 목록(Owner/Repo), 파일 확장자 필터(`.c`, `.cpp`).
    *   **Output**: `data/raw/` 디렉토리에 물리적으로 저장된 원본 파일 텍스트.

### 2.2. CSU-120: AST 구문 트리 그래프 파서 ([parser.py](file:///d:/Source/Private/LearnAI/src/data/parser.py))
*   **목적**: C/C++ 소스코드를 파싱하여 tree-sitter AST를 구축하고, 머신러닝 학습용 인접 그래프(NetworkX)로 구조화. C++ 구문 파싱을 위해 `tree-sitter-cpp`를 연동하여 파일 확장자별로 parser language 바인딩을 동적으로 스왑합니다.
*   **인터페이스 명세**:
    *   **Input**: C/C++ 소스코드 파일 경로.
    *   **Output**: `networkx.MultiDiGraph` (메모리상에 노드 구조체와 이웃 관계선 포인터들이 맵핑된 방향성 그래프 데이터 객체).

---

## 3. CSCI-200: 결합 규칙 엔진 및 데이터 합성 서브시스템

### 3.1. CSU-210: MISRA AST 규격 감지기 ([rules_detector.py](file:///d:/Source/Private/LearnAI/src/data/rules_detector.py))
*   **목적**: 구문 트리(AST)를 DFS(깊이 우선 탐색)로 돌며 **10대 MISRA C/C++ 핵심 규칙 위반**(Rule 15.6, 21.3, 5-2-4, 17.7, 21.8, 15.7, 12.1, 2.2, 15.5, 20.7)이 일어난 구문 노드를 정밀 진단하여 라벨링($y$ 정답값)을 부여.
*   **인터페이스 명세**:
    *   **Input**: CSU-120에서 빌드한 NetworkX AST 그래프 객체.
    *   **Output**: 각 위반 노드의 식별 ID 및 룰 분류 번호 매핑 테이블.

### 3.2. CSU-220: 코드 변이 및 결함 주입기 ([mutator.py](file:///d:/Source/Private/LearnAI/src/data/mutator.py))
*   **목적**: 정상 코드의 AST 바이트 오프셋에서 중괄호(`{ }`)를 공백으로 치환하여 컴파일 가능한 결함 코드(Mutant)를 강제 합성(Data Augmentation).
*   **인터페이스 명세**:
    *   **Input**: 규격을 통과한 정상 C/C++ 소스코드 파일 및 중괄호 오프셋 범위.
    *   **Output**: 디스크 상에 저장된 결함 주입 C/C++ 코드 파일.

### 3.3. CSU-230: PyG 텐서 데이터셋 빌더 ([dataset.py](file:///d:/Source/Private/LearnAI/src/data/dataset.py))
*   **목적**: 수집/합성된 원본 파일들의 문자열 노드 타입들을 정수 인덱스로 인코딩하고, 10대 규칙에 대한 분류 라벨(1: 복잡도/제어 구조 이탈류, 2: 동적 자원/위험 제어 탈취류)을 부여하여 `.pt` 파일로 디스크에 직렬화.
*   **인터페이스 명세**:
    *   **Input**: 수집된 Raw C/C++ 코드, 결함 주입 코드, 단어장 매퍼(`type_vocab.json`).
    *   **Output**: `data/processed/*.pt` (노드 행렬 `x` [N, 1], 인접 연결 리스트 행렬 `edge_index` [2, E], 정답 라벨 행렬 `y` [N] 으로 구성된 PyTorch 직렬화 텐서 바이너리).

---

## 4. CSCI-300: 딥러닝 기반 결함 분류 및 최적화 서브시스템

### 4.1. CSU-310: Graph Attention Network GNN 모델 ([gnn.py](file:///d:/Source/Private/LearnAI/src/models/gnn.py))
*   **목적**: 입력된 구문 그래프 행렬의 각 노드에 어텐션 가중치(Attention Weight)를 부여하며 주변 노드 정보들을 메시지 패싱(Message Passing)을 통해 취합, 최종 노드별 위반 확률 점수를 출력하는 딥러닝 연산 모듈.
*   **인터페이스 명세**:
    *   **Input**: `x` [N, 1], `edge_index` [2, E] (PyG Data 객체).
    *   **Output**: Log Softmax 확률 행렬 `out` [N, 3] (각 노드가 0: 정상, 1: 라벨 1 계열 규칙 위반, 2: 라벨 2 계열 규칙 위반일 실수 확률값).

### 4.2. CSU-320: 클래스 불균형 개선 Focal Loss 모듈 ([losses.py](file:///d:/Source/Private/LearnAI/src/models/losses.py))
*   **목적**: 정상 코드가 99% 이상인 상황에서 이미 잘 분류하는 노드는 학습 가중치를 0으로 깎고, 틀리고 있는 1% 미만의 결함 노드에 가중치를 지수적으로 폭증시켜 GNN 모델의 오탐률을 정밀 제어하는 수학적 Loss 파이프라인.
*   **인터페이스 명세**:
    *   **Input**: GNN 예측값 `out` [N, 3], 실제 정답 라벨 `y` [N], 포커싱 파라미터 `gamma`(=2.0).
    *   **Output**: 역전파(Backpropagation) 계산용 손실(Loss) 값.

---

## 5. CSCI-400: 문맥 인지형 교정 코드 생성 서브시스템

### 5.1. CSU-410: 코드 슬라이싱 기반 컨텍스트 추출기 ([context_extractor.py](file:///d:/Source/Private/LearnAI/src/data/context_extractor.py))
*   **목적**: GNN이 지목한 위반 노드 라인을 기준으로 원본 C/C++ 텍스트의 전후 $N$줄(Context)을 정확하게 슬라이싱하여 문장 텍스트로 합산 포맷팅.
*   **인터페이스 명세**:
    *   **Input**: 소스파일 경로, 1-indexed 위반 라인 번호, 규칙 이름.
    *   **Output**: 포맷팅된 프롬프트 텍스트 문자열 `[CLS] Rule: {rule} | Context: {code_text} [SEP]`.

### 5.2. CSU-420: T5 Seq2Seq 파인튜닝 학습엔진 ([train_transformer.py](file:///d:/Source/Private/LearnAI/src/models/train_transformer.py))
*   **목적**: 프롬프트 문자열을 입력받아 규칙에 완전히 부합하는 리팩토링된 코드를 문자열로 출력하도록 T5-small 트랜스포머 모델을 학습시키고 가중치를 로컬에 배포 저장.
*   **인터페이스 명세**:
    *   **Input**: 프롬프트-타겟 코드 학습 데이터 쌍.
    *   **Output**: `data/processed/codet5_misra_remediator/` 디렉토리에 보존된 트랜스포머 레이어 가중치 및 토크나이저 어휘 사전 파일들.

---

## 6. CSCI-500: 상용 배포 패키지 및 IDE 통신 서브시스템

### 6.1. CSU-510: End-to-End 통합 추론 파이프라인 ([inference_pipeline.py](file:///d:/Source/Private/LearnAI/src/models/inference_pipeline.py))
*   **목적**: CSCI-100의 파서와 CSCI-300의 GNN, 10대 규칙 정적 분석 엔진을 유기적으로 융합(Double-Verification)하고, 검출 결과를 토대로 AI 수정 제안 코드를 생성하는 하이브리드 추론 Orchestrator.
*   **인터페이스 명세**:
    *   **Input**: 분석 대상 C/C++ 파일 절대 경로.
    *   **Output**: 진단된 위반 항목 리스트(라인 번호, 10대 규칙명, 원본 코드, AI 추천 교정 패치 코드).

### 6.2. CSU-520: GNN 모델 ONNX 가속 컴파일러 ([export_onnx.py](file:///d:/Source/Private/LearnAI/src/models/export_onnx.py))
*   **목적**: 무겁고 종속성이 많은 PyTorch 포맷의 딥러닝 신경망을 기기 독립적이고 고속인 ONNX 바이너리 파일로 내보내기 수행.
*   **인터페이스 명세**:
    *   **Input**: PyTorch GNN 가중치 파일(`.pth`), 더미 텐서 입력 구조.
    *   **Output**: `data/processed/misra_gnn.onnx` (ONNX 가속 모델 파일).

### 6.3. CSU-530: Stdio JSON-RPC Language Server ([lsp_server.py](file:///d:/Source/Private/LearnAI/src/models/lsp_server.py))
*   **목적**: VSCode 및 IDE와 Stdio 파이프로 실시간 통신하며 10대 규칙 위반 코드를 검사해 에러 알림을 띄우고, 전구 클릭 시 AI 추천 코드를 Workspace 패치 구조로 반환.
*   **인터페이스 명세**:
    *   **Input**: 에디터에서 Stdio로 흘러들어오는 JSON-RPC 텍스트 스트림 (`textDocument/didSave` 등).
    *   **Output**: 에디터에 물결선을 그리게 만드는 JSON-RPC 진단 이벤트 알림 (`textDocument/publishDiagnostics`).

---

## 7. 🔄 CSCI 모듈간 물리적 데이터 흐름도 (Physical Data Flow)

```
[ IDE 저장 이벤트 (Client) ] 
      │ (C/C++ 파일 URI 스트림)
      ▼
[ CSU-530: lsp_server.py ] ──(urllib 문자열 디코딩)──> [ 로컬 절대 경로 문자열 ]
                                                            │
                                                            ▼
                                                [ CSU-120: parser.py ]
                                                            │
                                                      (tree-sitter AST 파싱)
                                                            │
                                                            ▼
                                                [ NetworkX MultiDiGraph ]
                                                            │
                                                   (CSU-230: PyG 변환 포매팅)
                                                            │
                                                            ▼
                                                [ PyG Data 텐서 객체 ]
                                                            │
                                                            ▼
                                                [ CSU-310: gnn.py (GNN) ]
                                                            │
                                                    (GATConv 어텐션 추론)
                                                            │
                                                            ▼
                                                [ log_softmax: [N, 3] 실숫값 ]
                                                            │
                                                      (argmax 연산 수행)
                                                            │
                                                            ▼
                                                [ 노드 클래스 판정 결과 ]
                                                  - 0: 정상, 1: 라벨 1 위반, 2: 라벨 2 위반
                                                            │
                                                            ▼ (10대 정적 규칙 검출 결과와 하이브리드 병합)
                                                [ 위반 라인 번호 및 규칙명 획득 ]
                                                            │
                                                            ▼
                                                [ CSU-410: context_extractor.py ]
                                                            │
                                                   (소스코드 N줄 텍스트 슬라이싱)
                                                            │
                                                            ▼
                                                [ 인풋용 프롬프트 텍스트 ]
                                                            │
                                                            ▼
                                                [ Transformer (CSU-420) ]
                                                            │
                                                  (Seq2Seq Tokenizer 인코딩/디코딩)
                                                            │
                                                            ▼
                                                [ AI 추천 교정안 소스코드 ]
                                                            │
                                                            ▼
                                                [ CSU-530: lsp_server.py ]
                                                            │
                                                  (JSON-RPC Diagnostics 포맷팅)
                                                            │
                                                            ▼
[ 에디터 경고 밑줄 & 전구 팝업 (Client) ] <──(Stdio JSON 스트림)┘
```
