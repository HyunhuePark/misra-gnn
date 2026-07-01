# 📚 AI 기반 MISRA C/C++ 정적 분석 프로젝트: 데이터 파이프라인 & AI 입문 가이드

본 문서는 파이썬 및 인공지능을 처음 접하는 개발자분들을 위해 프로젝트의 최종 C/C++ 하이브리드 아키텍처 구조, 핵심 외부 라이브러리, **AST(추상 구문 트리)**, **그래프 이론**, **GNN(그래프 신경망)** 및 **Transformer(해결사 모델)**의 개념과 연동 메커니즘을 상세히 설명한 **통합 학습 가이드북**입니다.

---

## 1. 📂 프로젝트 폴더 구조 및 역할 요약

본 프로젝트의 물리적 디렉토리 구조와 각 소스파일 및 유닛 테스트 모듈의 구체적 역할 명세는 다음과 같이 100% 일치하도록 정렬되어 있습니다.

```
d:/Source/Private/LearnAI/
├── Docs/                               # 프로젝트 설계 및 학습 가이드북 보관소
│   ├── [프로젝트 계획서] AI 기반 MISRA C_2012 정적 분석 모델 개발 V2.docx  # 원본 기획 워드 파일
│   ├── csci_csu_design_specification.md# C++ 공학 표준 CSCI / CSU 아키텍처 설계 명세서
│   ├── vscode_extension_guide.md       # LSP 클라이언트 TypeScript VSCode 확장 개발 명세 가이드
│   ├── walkthrough.md                  # Phase 1 ~ 5 E2E 통합 추론 및 유닛 테스트 최종 Walkthrough 검증서
│   ├── user_operation_manual.md        # [NEW] 분석기 가상환경 설치, 학습, 컴파일 통합 운용 설명서
│   ├── source_code_function_specification.md # [NEW] 파이썬 소스코드 핵심 함수/인터페이스 Step-by-step 설명서
│   └── study_guide_data_pipeline.md    # [본 문서] 데이터 파이프라인 & AI 입문 가이드
├── notebooks/                          # 데이터 분석 및 모델 검증용 주피터 노트북
│   └── AI_Study_Notebook.ipynb         # GNN, Focal Loss, ONNX 가속 검증 실습 노트북
├── src/                                # 메인 파이프라인 소스코드
│   ├── data/                           # 데이터 수집, 파싱, 라벨링, 컨텍스트 추출 모듈
│   │   ├── __init__.py                 # 패키지 선언자
│   │   ├── crawler.py                  # GitHub API 기반 C/C++ 소스코드 수집기
│   │   ├── parser.py                   # tree-sitter C/C++ 구문 트리(AST) 분석 및 NetworkX 그래프 생성기
│   │   ├── rules_detector.py           # AST 구문 기반 10대 핵심 MISRA 규칙 검출 패스 (C/C++ 규격 지원)
│   │   ├── mutator.py                  # 데이터 증강용 compound_statement 중괄호 소거 결함 주입기
│   │   ├── dataset.py                  # PyTorch Geometric (PyG) 텐서 데이터셋 직렬화 저장 모듈
│   │   └── context_extractor.py        # 위반 라인 전후 맥락 슬라이싱 및 CodeT5 입력 프롬프트 생성기
│   └── models/                         # GNN, Focal Loss 및 배포 서버 모델
│       ├── __init__.py                 # 패키지 선언자
│       ├── gnn.py                      # GATConv 레이어를 마운트한 MISRAGNN 신경망 모델
│       ├── losses.py                   # 클래스 극단 불균형 극복용 Focal Loss 수학 수식 연산 모듈
│       ├── train_gnn.py                # 클래스 가중치 기반 GNN 학습 모듈
│       ├── train_gnn_focal.py          # Focal Loss 가중 튜닝이 반영된 GNN 학습 모듈
│       ├── evaluate_gnn.py             # 오탐률(FPR) 및 정밀도/재현율 평가 벤치마커 리포터
│       ├── train_transformer.py        # HuggingFace T5-small 교정 제안 파인튜닝 엔진
│       ├── export_onnx.py              # 로컬 추론 가속 및 CPU 이식을 위한 ONNX 포팅 컴파일러
│       ├── lsp_server.py               # VSCode 확장과 Stdio 파이프로 실시간 통신하는 JSON-RPC LSP 서버
│       └── inference_pipeline.py       # 파싱 + GNN + 10대 정적 룰 병합 + T5 교정 E2E 통합 추론 엔진
├── tests/                              # 종합 유닛 테스트 검증 프레임워크
│   ├── sample_codes/                   # 규칙 위반/준수 예제 C/C++ 원본 파일 보관소
│   │   ├── rule_15_6_correct.c         # Rule 15.6 규격 준수 코드
│   │   └── rule_15_6_violation.c       # Rule 15.6 규격 위반 코드 (중괄호 소거)
│   └── test_data/                      # pytest 단위 모듈 검증 스크립트 모음 (18개 테스트 구성)
│       ├── __init__.py                 # 패키지 선언자
│       ├── test_parser.py              # tree-sitter C/C++ AST 파서 유닛 테스트
│       ├── test_mutator.py             # CCodeMutator 결함 주입 검증 유닛 테스트
│       ├── test_detector.py            # Heuristic 정적 룰 탐지 검증 유닛 테스트
│       ├── test_dataset.py             # PyG Dataset 직렬화 검증 유닛 테스트
│       ├── test_gnn.py                 # MISRAGNN 노드 분류 및 클래스 판정 유닛 테스트
│       ├── test_context_extractor.py   # 전후 문맥 코드 윈도우 슬라이싱 검증 유닛 테스트
│       ├── test_inference_pipeline.py  # E2E 추론 실행 검증 유닛 테스트
│       ├── test_phase4.py              # Focal Loss 및 GNN 벤치마커 동작 검증 유닛 테스트
│       ├── test_phase5.py              # ONNX 변환 및 LSP JSON-RPC 입출력 동작 검증 유닛 테스트
│       └── test_cpp_support.py         # C++ 파싱 및 10대 규칙(캐스팅 등) 탐지/교정 검증 유닛 테스트
└── data/                               # 로컬 데이터 저장소 (Git 관리 제외)
    ├── raw/                            # crawler.py가 수집한 순수 C/C++ 원본 파일들
    └── processed/                      # PyG 텐서 파일 (.pt), ONNX 바이너리 및 단어장
```

---

## 2. 🐍 파이썬 초보자를 위한 핵심 라이브러리 가이드

### 2.1. 기본 내장 라이브러리 (Python Standard Library)
*   **`os` (Operating System)**: 파일과 디렉토리 생성 및 파일 시스템 절대 경로 처리를 담당합니다.
*   **`sys` (System)**: 파이썬 실행 경로(`sys.path`) 조작 및 명령줄 파싱(`sys.argv`)을 수행합니다.
*   **`json`**: 메모리의 사전 객체(`dict`)를 디스크 파일(`.json`)로 직렬화하거나 그 역을 처리합니다.

### 2.2. 외부 전문 라이브러리 (Third-party Packages)
*   **`torch` (PyTorch)**: 다차원 실수 행렬인 **텐서(Tensor)** 계산을 고속 처리하는 인공지능 프레임워크입니다.
*   **`torch_geometric` (PyG)**: 노드와 연결선 정보로 구성된 비정형 그래프 데이터를 신경망 학습용 텐서 포맷으로 자동 변환해 줍니다.
*   **`tree-sitter-c` & `tree-sitter-cpp`**: 소스코드를 파싱하여 구문 노드(AST)로 구조화하는 현대 컴파일러 프론트엔드 파서입니다.
*   **`networkx`**: AST 트리 구조를 수학적인 그래프 자료구조(MultiDiGraph)로 맵핑하고 관리하는 탐색 라이브러리입니다.
*   **`onnx` & `onnxscript`**: 머신러닝 그래프 연산의 표준 포맷(Open Neural Exchange)을 읽고 쓰며 최적화 구조로 가속 포팅을 지원합니다.

---

## 3. 🌳 AST (Abstract Syntax Tree, 추상 구문 트리)

### 3.1. 왜 소스코드를 바로 AI에 학습시키지 않나요?
컴퓨터 소스코드는 텍스트(문자열) 덩어리입니다. 변수의 선언과 대입문, 조건 제어문(`if`, `for`) 간의 구조적 결합 관계나 문법적 의미를 텍스트 자체로는 포착하기 힘듭니다. 따라서 구문 분석기를 통해 소스코드를 문법 계층 구조로 펼쳐 놓은 것이 바로 **AST**입니다.

### 3.2. C/C++ 코드가 AST로 쪼개지는 예시
C/C++ 코드에서 C-Style Explicit Cast인 `int x = (int)y;`를 작성했다면, 구문 분석기(`tree-sitter-cpp`)는 이를 다음과 같이 부모-자식 관계를 가진 구문 트리 노드로 완벽히 해체합니다.

```
                      [declaration] (int x = (int)y;)
                      /            \
            [primitive_type]      [init_declarator] (x = (int)y)
                 (int)            /            \
                          [identifier]       [cast_expression] ((int)y)
                              (x)            /            \
                   [parenthesized_type_specifier]       [identifier]
                               (int)                         (y)
```

이 계층 구조 덕분에, GNN 모델은 `cast_expression` 노드가 어떤 타입의 변수와 결합했는지 구조적 특성을 기반으로 오탐 없이 `Rule 5-2-4` 위반을 검출할 수 있게 됩니다.

---

## 4. 🕸️ 그래프(Graph) 이론 기초

GNN(그래프 신경망)에 입력 데이터를 제공하기 위한 정적 분석 그래프는 다음과 같이 구성됩니다.

```
       ( Node 0 )  ───── AST_CHILD ────>  ( Node 1 )
      "if_statement"                     "compound_statement"
```

1.  **노드 (Node / Vertex)**:
    *   개별 AST 구문 요소(예: `if_statement` 키워드 노드, `identifier` 변수 노드 등)가 하나의 노드가 됩니다.
2.  **엣지 (Edge / Link)**:
    *   노드와 노드 사이를 이어주는 **관계선(화살표)**입니다. 노드 0에서 노드 1로의 자식 관계는 `AST_CHILD` 타입의 엣지로 맵핑됩니다.

---

## 5. 🧠 GNN (Graph Neural Network, 그래프 신경망)

GNN은 행렬 형태로 나열된 텍스트와 달리, **점과 선으로 구성된 구조 데이터를 처리하는 특화 딥러닝 아키텍처**입니다.

```
  [ 주변 노드 정보 (Neighbor Features) ] 
                 │
                 ▼ (Message Passing)
  [ 현재 노드 상태 업데이트 (Node State Update) ]
                 │
                 ▼ (Attention weight 적용: GATConv)
  [ 최종 노드 클래스 판정 (정상 / 15.6 계열 위반 / 21.3 계열 위반) ]
```

*   **동작 원리 (Message Passing)**: GNN은 각 노드가 가진 구문 타입 정수 번호와 함께 연결된 이웃 노드들의 특징을 관계선(Edge)을 타고 전파받아 합성(Aggregation)합니다.
*   **어텐션 메커니즘 (GATConv)**: 결함 검출 시 유독 중요한 의미를 가지는 이웃 관계선에 더 큰 가중치(Attention Weight)를 동적으로 배정하여 추론의 정확도를 끌어올립니다.

---

## 6. 🚀 Focal Loss 기법의 수학적 원리

클래스 불균형이 극도로 심한 소스코드 정적 분석 도메인에서 Focal Loss는 오탐을 제어하는 강력한 핵심 장치입니다.

### 6.1. 기존 Cross Entropy의 한계
일반적인 Cross Entropy Loss 식은 다음과 같습니다:
\[L_{ce} = -\log(p_t)\]
정상 코드 노드가 99%인 경우, AI는 99%의 흔하고 쉬운 정상 노드를 맞추는 데만 안주하여, 실제 1% 미만의 결함 노드를 틀리더라도 큰 제재를 받지 않아 **결함 미탐이 폭증**하게 됩니다.

### 6.2. Focal Loss의 수식 구조
Focal Loss는 예측 확률 \(p_t\)에 따른 조절 계수 \((1 - p_t)^\gamma\)를 추가로 곱해줍니다:
\[L_{fl} = -(1 - p_t)^\gamma \log(p_t)\]
*   **쉬운 샘플 (정상 노드)**: 잘 예측하므로 \(p_t \approx 0.99\)가 되어, \((1 - 0.99)^2 = 0.0001\)로 손실(Loss) 크기가 거의 0으로 증발합니다.
*   **어려운 샘플 (결함 노드)**: 분류에 헤매고 있어 \(p_t \approx 0.1\)인 경우, \((1 - 0.1)^2 = 0.81\)로 손실이 크게 증폭되어 AI가 이 소수 결함 노드의 특징을 학습하도록 가중치 업데이트(Gradient) 역량을 집중시킵니다.

---

## 7. 🤖 Transformer 해결사 모델 (CodeT5 / T5-small)

GNN이 결함 노드의 라인 위치를 탐지하면, 트랜스포머 모델이 활약하여 리팩토링된 안전한 코드를 생성합니다.

```
  [ Input Prompt ] ──> [ Encoder ] ──> [ Bottleneck Latent ] ──> [ Decoder ] ──> [ Output Code ]
`[CLS] Rule: Rule 15.6...`                                                   `if(x) { y=10; }`
```

1.  **인코더 (Encoder)**: 자연어와 소스코드로 구성된 입력 문맥 프롬프트를 딥러닝 벡터 행렬로 인코딩합니다.
2.  **디코더 (Decoder)**: 인코더가 압축한 문맥 벡터를 바탕으로, MISRA 규칙을 통과할 수 있는 **리팩토링된 완전한 C/C++ 소스코드** 문장 형태로 토큰별 확률 계산을 통해 자동 복원(Autoregressive Generation)을 수행합니다.

---

## 8. 🤝 하이브리드 정적 분석 철학 (Hybrid Static-AI Fusion)

안전-필수(Safety-Critical) 도메인에서는 확률에 의존하는 AI만으로 100% 무결점을 판정하기 어렵습니다. 따라서 본 프로젝트는 **하이브리드 융합 설계**를 기본 사상으로 고수합니다.

1.  **GNN Inspector**: 복잡한 제어 및 데이터 흐름 속 패턴을 읽어 오탐 없는 문맥 인지 스캔을 진행합니다.
2.  **Heuristic Rules Detector (Double-Check)**: 전통적이고 규칙이 엄격한 하드코딩 분석기가 **최종 10대 핵심 규칙 위반**을 한 번 더 정밀 정적 스캔하여 AI 예측과 병합(Union)합니다.
3.  **Remediation & Accept-Reject Diff**: AI 해결사가 최적의 교정 코드를 생성하면, 개발자는 에디터 화면에서 이전/이후 코드를 눈으로 직접 Git Diff 형태로 대조해 보고 명시적으로 승인(Accept)해야만 물리 파일에 교정 패치가 적용됩니다.

---

## 📝 통합 Q&A 입문 교안

### Q1. 파이썬 가상환경(`venv`)을 사용하는 이유는 무엇인가요?
*   **A**: 여러 파이썬 프로젝트를 개발할 때 각 라이브러리 버전이 꼬이는 문제를 차단하기 위함입니다. `venv`를 생성하고 활성화하면 해당 폴더 내부에만 패키지가 독립적으로 설치되어 시스템이 격리 보존됩니다.

### Q2. 룰 21.3(Dynamic memory allocation 금지)은 왜 임베디드나 차량 제어기에서 그렇게 중요한가요?
*   **A**: 임베디드 장치는 메모리(RAM) 용량이 매우 제한적입니다. `malloc` 이나 `new`를 통해 힙(Heap) 메모리를 동적으로 할당하고 해제하는 일을 반복하면 메모리 쪼개짐(단편화, Fragmentation)이 발생하며, 결국 중요한 순간에 메모리가 부족해 시스템이 뻗어버리는 대형 참사를 유발할 수 있기 때문입니다.

### Q3. AI가 제안하는 코드를 동의 없이 자동으로 바로 덮어쓰게 하면 안 되나요?
*   **A**: 절대 안 됩니다. AI가 100% 무결한 의미적 동작을 항상 보장할 수는 없으므로, 개발자에게 이전/이후 코드를 Git Diff 스타일로 보여주고 직접 선택(Accept/Reject)할 수 있게 하는 인터페이스(Code Action)를 제공해야 프로젝트 코드가 무단 훼손되는 사고를 막을 수 있습니다.

### Q4. C 소스코드(.c) 위주였던 프로젝트를 C++(.cpp) 소스 및 10대 규칙 분석으로 확장하기 위해 무엇이 바뀌었나요?
*   **A**: 세 가지 핵심 구조가 개정되었습니다.
    1.  **CSU-120 (파서)**: 파일 확장자를 감지하여 `tree-sitter-cpp` 바인딩 언어로 파싱하도록 동적 속성 할당을 추가하고, 전처리 매크로 노드의 전체 원본 텍스트도 추출 가능하게 튜닝했습니다.
    2.  **CSU-210 (규칙 감지기)**: C++에서 금지되는 explicit 캐스팅 `(int)x` 금지(Rule 5-2-4), 반환값 무시 방지(Rule 17.7), 금지 제어 함수 감지(Rule 21.8), if-else if 종결 else(Rule 15.7), 연산자 괄호 명시(Rule 12.1), 데드코드 감지(Rule 2.2), 다중 return 금지(Rule 15.5), 매크로 파라미터 괄호(Rule 20.7) 등 **총 10대 핵심 룰 스캔 패스**를 새로 장착했습니다.
    3.  **CSU-510 (추론 파이프라인)**: GNN이 10대 규칙에 대한 분류 라벨을 추론하는 동시에, 정적 규칙 검사기 결과와의 Double-Verification 융합을 거쳐 10가지 규칙 각각에 어울리는 최적의 AI Remediation 템플릿 코드를 자동 합성하도록 E2E 통로를 개량했습니다.
