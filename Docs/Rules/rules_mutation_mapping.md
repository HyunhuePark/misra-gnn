# 🗺️ MISRA 규칙 - 검출 및 변이 기능 매핑 정의서 (rules_mutation_mapping.md)

본 문서는 본 프로젝트에 구현된 10대 MISRA C/C++ 규칙과 이를 처리하는 검출 엔진(Detector) 및 데이터 합성 엔진(Mutator) 함수 간의 명시적 매핑 정의서입니다.

> [!TIP]
> 본 매핑 문서는 새로운 규칙 추가 시 반드시 동기화되어야 하며, 코드 구조와 규칙 규격 간의 연동 관계를 추적하는 데 필요한 탐색 자원을 획기적으로 절약해 줍니다.

---

## 1. MISRA 규칙별 검출-변이 기능 매핑 테이블

| MISRA 규칙 ID | GNN 라벨 분류 | 검출기 모듈 및 함수 (Detector) | 변이기 모듈 및 함수 (Mutator) | 변조 및 합성 전략 (Mutation Strategy) |
| :--- | :--- | :--- | :--- | :--- |
| **Rule 15.6** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_15_6](../../src/data/rules_detector.py#L8) | `mutator.py`<br>[mutate_rule_15_6](../../src/data/mutator.py#L48) | `if/for/while` 단일 문장 바디의 중괄호 `{ }` 소거 (공백 치환) |
| **Rule 21.3** | Label 2 (메모리) | `rules_detector.py`<br>[detect_rule_21_3](../../src/data/rules_detector.py#L53) | `mutator.py`<br>[mutate_rule_21_3](../../src/data/mutator.py#L64) | 포인터 초기화 구문을 `malloc(sizeof(T))` 강제 호출 구문으로 치환 |
| **Rule 5-2-4** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_cpp_5_2_4](../../src/data/rules_detector.py#L76) | `mutator.py`<br>[mutate_rule_5_2_4](../../src/data/mutator.py#L93) | C++ 명시적 캐스트(`static_cast` 등)를 C스타일 캐스트 `(type)val`로 강제 치환 |
| **Rule 17.7** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_17_7](../../src/data/rules_detector.py#L96) | `mutator.py`<br>[mutate_rule_17_7](../../src/data/mutator.py#L118) | 반환 값을 대입받아 사용하는 구문을 대입 없는 함수 단독 호출문으로 분리 치환 |
| **Rule 21.8** | Label 2 (메모리) | `rules_detector.py`<br>[detect_rule_21_8](../../src/data/rules_detector.py#L123) | `mutator.py`<br>[mutate_rule_21_8](../../src/data/mutator.py#L148) | 정상적인 `return X;` 구문을 금지된 종료 함수 `exit(0);` 호출문으로 치환 |
| **Rule 15.7** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_15_7](../../src/data/rules_detector.py#L140) | `mutator.py`<br>[mutate_rule_15_7](../../src/data/mutator.py#L162) | `if - else if` 체인의 마지막 터미널 `else` 블록을 공백 소거하여 제거 |
| **Rule 12.1** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_12_1](../../src/data/rules_detector.py#L177) | `mutator.py`<br>[mutate_rule_12_1](../../src/data/mutator.py#L190) | 연산자 우선순위를 규정하는 명시적 괄호 표현식의 `(`, `)` 문자 소거 |
| **Rule 2.2** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_2_2](../../src/data/rules_detector.py#L195) | `mutator.py`<br>[mutate_rule_2_2](../../src/data/mutator.py#L202) | 함수 블록(`{ }`)의 진입부에 부작용(Side effect) 없는 무효 식 `0;` 강제 삽입 |
| **Rule 15.5** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_15_5](../../src/data/rules_detector.py#L221) | `mutator.py`<br>[mutate_rule_15_5](../../src/data/mutator.py#L213) | 함수의 서두에 조기 리턴문 `return;` 또는 `return 0;`을 강제로 주입 |
| **Rule 20.7** | Label 1 (제어 구조) | `rules_detector.py`<br>[detect_rule_20_7](../../src/data/rules_detector.py#L250) | `mutator.py`<br>[mutate_rule_20_7](../../src/data/mutator.py#L226) | 매크로 전개식 내 인자를 감싼 명시적 괄호 문자를 공백 소거하여 제거 |

---

## 2. GNN 분류 라벨과 물리적 타겟 매핑

GNN 신경망(`gnn.py`)의 출력값 `out` [N, 3]은 아르그맥스(Argmax)를 통해 다음과 같이 물리적 분류 라벨 데이터와 직결됩니다.

* **Label 0 (Compliant)**: 규칙 위반이 발견되지 않은 정상 구문 노드.
* **Label 1 (Control & Syntax Violations)**: 구조 제어 흐름, 캐스팅 양식, 연산자 우선순위, 데드코드, 재귀, 다중 리턴 등 구문 구조적 결함 노드군.
  * *매핑 규칙*: Rule 15.6, Rule 5-2-4, Rule 17.7, Rule 15.7, Rule 12.1, Rule 2.2, Rule 15.5, Rule 20.7
* **Label 2 (Memory & Resource Violations)**: 동적 메모리 할당(malloc/free 등), 시스템 제어권 탈취 함수(exit/system 등) 호출 등 시스템 자원에 직결된 위반 노드군.
  * *매핑 규칙*: Rule 21.3, Rule 21.8
