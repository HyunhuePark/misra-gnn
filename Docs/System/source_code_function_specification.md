# 📑 소스코드 함수 명세 및 스텝 바이 스텝 학습서 (Source Code Function Specification)

본 문서는 파이썬 소스코드의 구조를 직접 뜯어보고 AI 데이터 파이프라인의 흐름을 공부하고자 하는 개발자분을 위해, **1단계부터 5단계까지의 주요 파일 내 핵심 함수들의 역할, 인터페이스(인풋/아웃풋), 동작 순서를 스텝 바이 스텝으로 정리한 세부 명세서**입니다.

---

## 📂 [Step 1] 데이터 수집 및 구문 파싱 (CSCI-100)

### 1.1. crawler.py ([crawler.py](../../src/data/crawler.py))
GitHub 저장소로부터 C/C++ 소스코드 파일을 수집하는 유틸리티 모듈입니다.

*   `crawl_github_repository(owner, repo, target_dir)`
    *   **목적**: 특정 GitHub 저장소의 트리 API를 재귀적으로 호출하여 파일 목록을 조회하고 C/C++ 확장자 파일을 다운로드합니다.
    *   **인풋**: `owner` (소유자명 문자열), `repo` (저장소명 문자열), `target_dir` (저장 디렉토리 경로 문자열)
    *   **아웃풋**: 없음 (물리 파일 다운로드 저장)
*   `download_raw_file(download_url, save_path)`
    *   **목적**: GitHub raw 파일 URL로부터 소스코드 바이트 데이터를 스트리밍으로 다운로드하여 디스크에 씁니다.
    *   **인풋**: `download_url` (URL 문자열), `save_path` (저장할 절대 경로)
    *   **아웃풋**: `bool` (다운로드 성공 여부)

### 1.2. parser.py ([parser.py](../../src/data/parser.py))
tree-sitter 구문 파서를 이용해 소스코드를 추상 구문 트리(AST)로 빌드하고, 이를 NetworkX의 MultiDiGraph 구조체로 매핑합니다.

*   `parse_code(code_bytes, is_cpp=False)`
    *   **목적**: C 또는 C++ 언어 문법 사양으로 tree-sitter 파서를 바인딩하여 텍스트 소스를 AST 트리 객체로 변환합니다.
    *   **인풋**: `code_bytes` (원본 코드의 byte 데이터), `is_cpp` (C++ 문법 적용 여부 부울값)
    *   **아웃풋**: `tree_sitter.Tree` (구문 트리 루트 노드)
*   `ast_to_networkx(node, graph=None, parent_id=None, node_counter=0)`
    *   **목적**: tree-sitter 트리 노드를 재귀적으로 DFS(깊이 우선 탐색) 순회하며 NetworkX 그래프 객체에 노드와 엣지(`AST_CHILD` 속성)를 동적 추가합니다.
    *   **인풋**: `node` (현재 순회 중인 AST 노드), `graph` (NetworkX 그래프), `parent_id` (부모 노드 번호), `node_counter` (노드 식별 ID 일련번호)
    *   **아웃풋**: `tuple(nx.MultiDiGraph, int)` (빌드 완료된 그래프 객체와 다음 노드 ID 번호)
*   `parse_file_to_graph(file_path)`
    *   **목적**: 파일 경로를 입력받아 디스크에서 바이너리로 읽은 후, 파싱과 NetworkX 매핑을 한 번에 실행하는 통합 인터페이스입니다.
    *   **인풋**: `file_path` (소스파일 경로)
    *   **아웃풋**: `nx.MultiDiGraph` (메모리상에 복원된 노드-엣지 그래프)

---

## 📂 [Step 2] 규칙 감지 및 결함 데이터 합성 (CSCI-200)

### 2.1. rules_detector.py ([rules_detector.py](../../src/data/rules_detector.py))
AST 구문 노드의 타입 및 텍스트 구조를 스캔하여 10대 핵심 MISRA C/C++ 위반을 잡아내는 Heuristic 규칙 엔진입니다.

*   `detect_rule_15_6(graph)`: `if/for/while` 노드의 하위에 중괄호(`compound_statement`)가 누락되었는지 확인합니다.
*   `detect_rule_21_3(graph)`: `malloc/calloc/realloc/free` 함수 호출 노드가 존재하는지 탐색합니다.
*   `detect_rule_cpp_5_2_4(graph)`: C++ 소스에서 explicit 캐스팅 대신 C스타일 강제 형변환(`cast_expression`)이 쓰였는지 탐색합니다.
*   `detect_rule_17_7(graph)`: 반환 값이 있는 일반 함수의 반환 데이터가 사용되지 않고 버려졌는지 식별합니다. (단, printf 등 I/O 무시 목록은 필터링 예외 처리)
*   `detect_rule_21_8(graph)`: 안전-필수 시스템에서 금지하는 `exit/abort/system` 등의 시스템 제어권 호출 노드를 확인합니다.
*   `detect_rule_15_7(graph)`: `if - else if` 분기 구조의 마지막에 종결 `else` 블록이 누락되었는지 추적합니다.
*   `detect_rule_12_1(graph)`: 중첩된 수식 연산자에서 괄호(`()`)를 사용해 우선순위를 명시하지 않은 식을 감지합니다.
*   `detect_rule_2_2(graph)`: 빈 문장 `;` 단독 존재 또는 대입 없이 변수나 상수만 적혀 있어 부작용이 없는 무효 식(Dead Code)을 감지합니다.
*   `detect_rule_15_5(graph)`: 한 함수 바디 내에 2개 이상의 다중 exit `return` 문이 사용되었는지 추적합니다.
*   `detect_rule_20_7(graph)`: `#define` 매크로 인자가 치환 전개식 내에서 괄호 `(x)` 형태로 안전하게 감싸지지 않았는지 매치합니다.
*   `run_all_rules(graph)`
    *   **목적**: 위 10개 규칙 감지 함수들을 차례로 호출하여 위반이 발생한 모든 노드 ID, 라인 정보, 위반 규칙명을 종합 맵으로 수집해 반환합니다.
    *   **인풋**: `graph` (CSU-120 파서가 출력한 NetworkX 그래프)
    *   **아웃풋**: `list[dict]` (검출된 위반 사항들의 JSON 형태 정보 리스트)

### 2.2. mutator.py ([mutator.py](../../src/data/mutator.py))
정상 코드의 AST 분석을 기초로 10대 MISRA C/C++ 규칙 위반 결함을 인위적으로 합성하며, 단일 결함 및 조합 복합 결함 모드를 통해 1:N 오답 코드를 양산하는 변이 엔진 클래스(`CCodeMutator`)입니다.

*   `gather_all_candidates(root)`
    *   **목적**: 입력받은 AST 루트 노드로부터 10대 규칙에 부합하는 모든 변이 가능 후보 지점(Candidate)을 스캔하여 리스트로 취합합니다.
    *   **인풋**: `root` (tree-sitter AST 루트 노드)
    *   **아웃풋**: `list[tuple]` (각 항목은 `(rule_name, candidate_data, mutate_fn)` 구조의 튜플)
*   `generate_combinatorial_mutants(file_path, max_mutants_per_file=20)`
    *   **목적**: 정상 파일을 읽어 발견된 변이 후보들을 수학적 부분집합 조합으로 결합하고, 조합 폭발 방지 및 랜덤 샘플링 알고리즘을 적용하여 한 파일로부터 복수의 복합 결함 오답 코드들을 대량 생성합니다.
    *   **조합 수립 로직**:
        *   총 후보 수 $K \le 5$인 경우: 전체 공집합을 제외한 $2^K - 1$개 조합 전량 생성.
        *   총 후보 수 $K > 5$인 경우: 파일당 최대 개수 상한 내에서, 모든 1-Fault 단일 결함($K$개) 우선 생성 ➔ 모든 2-Fault 이중 결함 무작위 셔플링 후 상한까지 채움 ➔ 여유분 발생 시 3-Fault 이상 다중 결함 샘플링 적용.
    *   **치환 오프셋 정합성 보장**: 다중 결함 변이 적용 시 문자열 크기 변경에 따른 앞선 노드 인덱스 틀어짐을 차단하기 위해, 선택된 후보 리스트를 파일의 끝에서부터(start_byte 기준 내림차순) 역순으로 정렬하여 점진적 치환을 진행합니다.
    *   **인풋**: `file_path` (원본 정상 코드 경로), `max_mutants_per_file` (파일당 생성할 최대 오답 개수)
    *   **아웃풋**: `list[str]` (위반 결함들이 주입된 변이 C/C++ 소스코드 텍스트 목록)
*   `mutate_rule_15_6`, `mutate_rule_21_3`, `mutate_rule_5_2_4`, `mutate_rule_17_7`, `mutate_rule_21_8`, `mutate_rule_15_7`, `mutate_rule_12_1`, `mutate_rule_2_2`, `mutate_rule_15_5`, `mutate_rule_20_7`
    *   **목적**: 10대 규칙 각각에 특화된 소스코드 변이 바이트 치환 및 오프셋 보존 연산 헬퍼 메서드군입니다.
    *   **인풋**: `code_bytes` (원본 바이트 스트림), `candidate` (치환 대상 노드/데이터), `is_cpp` (C++ 문법 적용 여부)
    *   **아웃풋**: `bytes` (치환 완료된 결함 주입 소스코드 바이트 스트림)

### 2.3. dataset.py ([dataset.py](../../src/data/dataset.py))
NetworkX 그래프와 Heuristic 위반 라벨 정보를 PyTorch Geometric 텐서 객체(`data.pt`)로 직렬화 빌드합니다.

*   `networkx_to_pyg(graph, violations)`
    *   **목적**: NetworkX의 구문 타입 문자열들을 사전에 훈련된 vocab에 맞춰 정수 ID로 인코딩하고, 10대 규칙 라벨에 따라 타겟 텐서 `y` (0: 정상, 1: 제어구조류 위반, 2: 메모리/자원 자율제어권 이탈류 위반)를 할당하여 PyG의 `Data` 인스턴스로 변환합니다.
    *   **인풋**: `graph` (NetworkX 그래프), `violations` (CSU-210 규칙 엔진의 검출 위반 리스트)
    *   **아웃풋**: `torch_geometric.data.Data` (노드 행렬 `x`, 엣지 인덱스 `edge_index`가 생성된 텐서 객체)

---

## 📂 [Step 3] AI 모델 설계 및 오탐 억제 훈련 (CSCI-300 & 400)

### 3.1. gnn.py ([gnn.py](../../src/models/gnn.py))
*   `MISRAGNN.__init__(self, vocab_size, embed_dim=64, hidden_dim=64, num_classes=3)`
    *   **목적**: 단어 임베딩 레이어, **2개 계층의 Graph Attention Network(GATConv)** 인접 정보 어텐션 가중치 레이어 및 최종 클래스 분류용 리니어 헤드를 선언합니다.
*   `forward(self, data)`
    *   **목적**: 입력 그래프 `data.x`의 타입 정수를 임베딩 벡터로 사상한 후, 이웃 엣지 구조 `data.edge_index`를 따라 어텐션을 주고받아 메시지를 패싱하고 최종 노드 단위 분류 로짓(Log-softmax)을 구합니다.
    *   **인풋**: `torch_geometric.data.Data` 객체
    *   **아웃풋**: `torch.Tensor` (크기: `[N, 3]`)

### 3.2. losses.py ([losses.py](../../src/models/losses.py))
*   `FocalLoss.forward(self, inputs, targets)`
    *   **목적**: 정상 코드(Class 0)가 대다수인 상황에서, 정답을 높은 확률로 맞춘 노드들의 기여도는 0에 가깝게 소거(`(1 - p_t)^gamma`)하고 틀린 소수 결함 노드의 손실율을 집중 증폭시켜 GNN 오탐률을 정밀 튜닝합니다.
    *   **인풋**: `inputs` (GNN 예측 로짓 텐서), `targets` (실제 정답 라벨 텐서)
    *   **아웃풋**: `torch.Tensor` (오차 역전파용 최종 훈련 Loss 값)

### 3.3. context_extractor.py ([context_extractor.py](../../src/data/context_extractor.py))
*   `extract_context(file_path, line_num, rule_name)`
    *   **목적**: 위반이 발생한 대상 라인을 감싸는 전후 $N$줄의 코드 버퍼를 슬라이싱하고, T5 트랜스포머의 추론 제안용 템플릿(프롬프트) 문자열로 구성합니다.
    *   **인풋**: `file_path` (소스파일 경로), `line_num` (위반 라인), `rule_name` (위반 규칙)
    *   **아웃풋**: `dict` (프롬프트 문자열 `prompt` 및 타겟 라인의 원본 코드 `target_line_code` 맵)

---

## 📂 [Step 4] E2E 통합 추론 및 LSP 서버 구동 (CSCI-500)

### 4.1. inference_pipeline.py ([inference_pipeline.py](../../src/models/inference_pipeline.py))
*   `run_pipeline(c_file_path)`
    *   **목적**:
        1. 파서(`CCodeParser`)를 가동해 NetworkX AST 빌드.
        2. 빌드된 AST를 PyG 텐서로 포맷팅하고 훈련된 GNN 가중치를 태워 클래스 추론 실행.
        3. 정적 규칙 체커(`MISRADetector`)를 실행해 10대 규칙에 대한 2중 안전 장치(Double-Verification) 확보.
        4. GNN의 클래스 1, 2 판정 노드와 정적 감지기의 검출 지점을 병합(Union)하여 최종 유일 위반 라인 선별.
        5. 컨텍스트 추출기(`ContextExtractor`)를 경유해 프롬프트를 만들고, 해결사 AI(T5)가 이를 바탕으로 10대 규칙 각각의 리팩토링 제안 코드를 완성해 반환합니다.
    *   **인풋**: `c_file_path` (스캔 대상 소스파일 경로)
    *   **아웃풋**: `list[dict]` (라인 번호, 규칙명, 제안 패치 코드가 묶인 최종 추론 배열)

### 4.2. lsp_server.py ([lsp_server.py](../../src/models/lsp_server.py))
VSCode 에디터와 Stdio 표준 파이프로 대화하는 JSON-RPC 백엔드 데몬 서버입니다.

*   `publish_diagnostics(c_file_path)`
    *   **목적**: `inference_pipeline.run_pipeline`을 때려 검출된 위반 리스트를 획득하고, VSCode 규격인 `textDocument/publishDiagnostics` 에러 알림 JSON-RPC 스트림으로 변환해 표준 출력(`sys.stdout`)에 밀어 넣습니다.
    *   **인풋**: `c_file_path` (저장된 C/C++ 파일 경로)
    *   **아웃풋**: 없음 (표준 출력으로 JSON 메시지 방출)
*   `serve_stdio()`
    *   **목적**: 무한 루프를 돌며 VSCode에서 표준 입력(`sys.stdin`)으로 날아오는 JSON-RPC 요청 헤더/바디 데이터를 기계적으로 파싱하고, `didSave`, `didOpen` 이벤트에 맞게 `publish_diagnostics`를 가동하는 통신 핸들러입니다.
    *   **인풋/아웃풋**: 표준 입출력 스트림
