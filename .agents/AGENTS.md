# 🤖 AI 기반 MISRA C/C++ 정적 분석 프로젝트: 에이전트 개발 표준 및 상태 정의서 (AGENTS.md)

본 문서는 에이전트(Antigravity)가 이 워크스페이스에 진입할 때마다 **프로젝트의 상태, 완료된 기준점(Baseline), 향후 개발 로드맵, 그리고 엄격히 준수해야 하는 개발 표준 규칙**을 즉시 읽고 기억할 수 있도록 정의한 **싱글 소스 오브 트루스(Single Source of Truth)**입니다.

---

## 1. 📋 프로젝트 개요 (Project Overview)

*   **목적**: C/C++ 소스코드 내 MISRA C:2012 / MISRA C++ 규격 위반 여부를 정확히 진단하고, AI 기반의 안전한 코드 리팩토링 교정(Remediation) 가이드를 제공하는 정적 분석 도구 개발.
*   **아키텍처**:
    *   **1단계 (GNN - The Inspector)**: tree-sitter 파서로 빌드된 AST 구문 트리 그래프(NetworkX/PyG) 구조를 전파받아 Graph Attention Network(GAT)를 통해 구조적 결함 노드 식별.
    *   **2단계 (Transformer - The Consultant)**: GNN이 지목한 결함 부위의 문맥(Context)을 입력받아 CodeT5/T5-small Seq2Seq 모델이 교정된 패치 소스코드 자동 생성.
    *   **융합 검증 (Double-Verification)**: 오탐 최소화를 위해 GNN의 딥러닝 추론 결과와 10대 규칙 Heuristic 정적 검출기 결과를 결합(Union)하여 최종 경고 도출.
*   **핵심 제약 조건**: 상용 서비스 배포를 위해 GPL/AGPL 등의 전염성 라이선스 코드는 프로젝트 의존성 및 데이터 수집 대상에서 원천 배제합니다 (MIT, Apache 2.0, BSD 라이선스만 허용).

---

## 2. 📚 워크스페이스 필수 참고 문서 (Essential Project Documents)

> [!IMPORTANT]
> 이 워크스페이스에 진입하여 개발 및 유지보수를 수행하는 모든 에이전트와 개발자는 다음 문서들을 반드시 순서대로 열람하여 숙지해야 합니다.

1.  **[CSCI/CSU 아키텍처 설계 명세서](../Docs/System/csci_csu_design_specification.md)**
    *   **내용**: 시스템의 CSCI/CSU 모듈 분류 체계, 물리적 데이터 흐름, tree-sitter AST 파서 설계 사상 기술.
2.  **[소스코드 함수 명세서](../Docs/System/source_code_function_specification.md)**
    *   **내용**: 메인 데이터 수집, 파싱, 라벨링, 변이, GNN, Transformer, LSP 서버 연동 백엔드의 핵심 함수 I/O 및 스텝 바이 스텝 동작 흐름 세부 명세.
3.  **[최종 검증 및 Walkthrough 보고서](../Docs/Verification/walkthrough.md)**
    *   **내용**: 10대 핵심 규칙 지원 현황, Pytest 20개 테스트 전체 통과 지표, GNN Focal Loss 벤치마킹 성능 결과 최종 정리.
4.  **[데이터 파이프라인 & AI 가이드북](../Docs/Guides/study_guide_data_pipeline.md)**
    *   **내용**: AST(추상 구문 트리), 그래프 이론, GNN(Graph Attention Network), Focal Loss 및 T5 트랜스포머의 기술적/수학적 연동 메커니즘 설명.
5.  **[사용자 운용 매뉴얼](../Docs/Guides/user_operation_manual.md)**
    *   **내용**: 가상환경 셋업, CLI E2E 분석 추론 실행, ONNX 빌드, LSP 서버 기동 및 주피터 실습 노트북 운용법 기술.

---

## 3. 📐 영구 개발 표준 규칙 (Permanent Workspace Rules)

> [!IMPORTANT]
> 이 프로젝트에 기여하는 모든 에이전트와 개발자는 다음의 표준 개발 규칙을 반드시 준수해야 합니다.

### 규칙 1: 새 규칙 검출기 추가 시 변이기(Mutator) 동시 구현 및 매핑 문서 갱신 의무
*   `rules_detector.py`에 새로운 MISRA 탐지 규칙을 장착할 때는, 해당 규칙의 오답 코드를 인위적으로 합성해 내는 변이(Mutation) 생성 함수를 `src/data/mutator.py`에 **동시에 구현**해야 합니다.
*   변이기 구현이 완료되면, 규칙 ID와 구현 함수 및 변이 헬퍼 간의 명확한 구조적 매핑 명세를 **즉시 [rules_mutation_mapping.md](../Docs/Rules/rules_mutation_mapping.md)에 동기화하여 갱신**해야 합니다.

### 규칙 2: 기능 구현에 따른 규칙 정리 및 별도 매핑 산출물 정의 의무
*   프로젝트에 기능(Feature)이나 탐지 규칙이 추가/개선되는 경우, 해당 기능이 충족하거나 타겟으로 하는 규칙들을 정리한 **문서를 생성**해야 합니다.
*   또한 해당 기능 코드(CSU 함수 단위)와 타겟 규칙 간의 연동 매칭 관계를 명확하게 드러내는 **별도의 매핑 문서(Mapping Document)**를 생성하거나 갱신하여 상호 추적 자원의 낭비를 막아야 합니다.

### 규칙 3: 오프셋 보존형 변이(Offset-Preserving Mutation) 기법 사용
*   변이기를 통해 소스코드를 변조할 때는 치환되고 남는 원래 텍스트의 크기만큼 공백으로 채워 넣거나, 오프셋이 바뀔 경우 뒤에서부터 순차 치환하는 기법을 사용해야 합니다.
*   구체적인 변조 및 치환 규격은 **[오프셋 보존형 소스코드 변이 세부 규격서](../Docs/Rules/mutation_rules.md)**에 명문화되어 있으며 이를 준수해야 합니다.

### 규칙 4: 조합 복합 결함(Combinatorial Multi-Fault) 모드 제공
*   변이 엔진은 1:1 단일 결함 오답 생성 외에도, 여러 규칙 위반 후보군 중 다수 개를 조합하여 하나의 파일 안에 혼재시키는 복합 결함 모드를 상시 지원해야 합니다.
*   구체적인 조합 폭발 방지 수학 알고리즘 및 1:N 샘플링 전략은 **[다중/복합 결함 변이 조합 생성 전략서](../Docs/Rules/combinatorial_mutation_strategy.md)**에 명문화되어 있으며 이를 준수해야 합니다.

### 규칙 5: 기능 업데이트 시 실습 주피터 노트북 및 관련 문서 동기화 의무
*   소스코드 구조, 핵심 함수 인터페이스(I/O), 또는 파이프라인 엔진 기능에 변경 및 업데이트가 발생할 경우, 연구/사용자가 직접 기동해보는 실습용 주피터 노트북(`notebooks/AI_Study_Notebook.ipynb` 등)과 시스템 매뉴얼 및 사양 문서를 **반드시 동시에 최신 버전으로 갱신하여 동기화**해야 합니다.
*   이를 통해 주피터 노트북과 매뉴얼이 작동하지 않는 예전 버전으로 남아서 발생하는 학습 정체 및 검증 누수를 방지합니다.

---

## 4. 🎯 현재 개발 기준점 (Baseline Accomplishments)

*   **구문 분석 및 전처리**: C/C++ 다중 구문 tree-sitter 파싱 및 NetworkX 그래프 변환 구조 완성 (`parser.py`).
*   **위반 검출 엔진**: 10대 핵심 MISRA C/C++ 검출기 완성 (`rules_detector.py`).
*   **라벨링 & 결함 합성 엔진**:
    *   10대 규칙 전체 단일 및 다중 복합 결함(1:N) 조합 변이 엔진 개발 완료 (`mutator.py`).
    *   조합 폭발 방지 및 역순 바이트 오프셋 치환 기반 오프셋 보존형 소스 변조 기술 완비.
    *   MISRA 규칙과 탐지/변이 소스코드 함수 간의 명시적 [rules_mutation_mapping.md](../Docs/Rules/rules_mutation_mapping.md) 정의 및 치환 규격 정립.
*   **데이터셋 파이프라인**: 10대 규칙 3대 라벨링 분류 체계를 반영한 PyG 데이터셋 직렬화 파이프라인 완성 (`dataset.py`).
*   **AI 모델 엔진**:
    *   Focal Loss 기반 클래스 불균형 개선 GNN 트레이너 및 오탐률 평가 엔진 완비 (`gnn.py`, `losses.py`, `train_gnn_focal.py`, `evaluate_gnn.py`).
    *   T5-small 기반 문맥 인지 리메디에이터 학습 엔진 완비 (`train_transformer.py`).
*   **상용 패키징 & IDE LSP 연동**: ONNX 모델 컴파일러 (`export_onnx.py`) 및 VSCode 실시간 물결선/에러 알림을 위한 JSON-RPC LSP 서버 (`lsp_server.py`) 구축 완료.
*   **유닛 테스트 및 검증**: 복합 결함 검출 연동 테스트를 포함한 **20개 전체 테스트 케이스 pytest 100% 통과**.
*   **학습 주피터 노트북**: 10대 규칙 라벨링 수정 및 `CCodeMutator` E2E 다중 변이 합성 실습 셀 보강 (`AI_Study_Notebook.ipynb`).

---

## 5. 🛠️ 향후 확장 개발 로드맵 (Future Roadmap)

1.  **로컬 헤더 수집 및 인라인 병합 (Header Collector & Inlining)**:
    *   컴파일러 툴체인(LLVM/Clang) 없이도 로컬 `#include "..."` 파일을 검색하여 소스코드 AST와 헤더 AST의 그래프를 인라인 결합(`CALL_EDGE` 생성)하여 프로젝트 횡단 분석 지원.
2.  **시스템 헤더 추출기 (System Header Extractor)**:
    *   타겟 빌드 환경에서 컴파일러 include 탐색 경로를 추출하고 시스템 헤더 파일 트리 구조를 압축해 로컬 호스트 분석기에 제공하여 표준 타입(예: `size_t`) 바인딩 보장.
3.  **빌드 플래그 및 매크로 정의 수집기 (Build Flag & Macro Extractor)**:
    *   Unix 빌드 시스템(CMake, Makefile) 및 Windows MSBuild 솔루션 파일(`.sln`, `.vcxproj`) XML 분석을 통해 조건부 컴파일 플래그(`-D`, PreprocessorDefinitions) 및 헤더 경로를 추출해 파서 전처리에 동적 바인딩.
4.  **CFG/DFG 분석 통합 및 이종 그래프 GNN (HeteroGNN) 확장**:
    *   실행 흐름(`CFG_NEXT`) 및 데이터 수명/정의 흐름(`DFG_USE`)을 엣지로 추가하여 PyG의 `HeteroGNN` 모델을 통한 복잡 데이터 흐름 분석 구현.
