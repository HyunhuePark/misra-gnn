# 🔌 VSCode Extension (LSP Client) 개발 및 연동 가이드

본 문서는 파이썬으로 작성된 GNN+Transformer AI 진단 백엔드 서버(`src/models/lsp_server.py`)와 에디터(VSCode)를 실시간으로 연결하여 에디터상에 경고 물결선(Diagnostics)을 그리고 전구 아이콘(Quick Fix)을 클릭했을 때 AI 개선 패치를 자동 적용하게 해주는 **VSCode Extension(시제품) 구현 명세서**입니다.

---

## 1. 연동 시스템 아키텍처 (Stdio LSP Pipe)

```
[ VSCode Editor (Client) ]
    │  (TypeScript)
    │  - 파일 열기/저장 감지 (didOpen, didSave)
    │  - 에러 물결선 렌더링 (Diagnostics)
    │  - 전구 아이콘 Quick Fix 제공 (Code Action)
    ▼ ▲
  [ Stdio JSON-RPC Stream Pipe ] (Content-Length: ... \r\n\r\n {json})
    ▼ ▲
[ Python LSP Server (lsp_server.py) ]
    │  (Python backend)
    ├──> CCodeParser (AST & Graph Generation)
    ├──> MISRAGNN (GNN 위반 노드 추론)
    └──> ContextExtractor + T5 Transformer (교정 코드 생성)
```

---

## 2. VSCode Extension 프로젝트 파일 구성

VSCode 확장을 로컬 개발 폴더(예: `misra-ai-analyzer/`)에 생성하고 아래의 두 파일을 복사하여 넣습니다.

### 2.1. `package.json` [NEW] [vscode-config](file:///d:/Source/Private/LearnAI/Docs/package.json)
VSCode 마켓플레이스 사양 및 백엔드 실행 커맨드를 정의하는 설정 파일입니다.
```json
{
  "name": "misra-ai-analyzer",
  "displayName": "MISRA C AI Static Analyzer",
  "description": "Real-time MISRA C compliance checker using GNN & T5",
  "version": "0.1.0",
  "publisher": "LearnAI-Team",
  "engines": {
    "vscode": "^1.75.0"
  },
  "categories": [
    "Linters",
    "Programming Languages"
  ],
  "activationEvents": [
    "onLanguage:c",
    "onLanguage:cpp"
  ],
  "main": "./out/extension.js",
  "contributes": {
    "configuration": {
      "type": "object",
      "title": "MISRA AI Config",
      "properties": {
        "misraAI.pythonPath": {
          "type": "string",
          "default": "python",
          "description": "Path to the python virtual environment executable."
        },
        "misraAI.serverPath": {
          "type": "string",
          "default": "src/models/lsp_server.py",
          "description": "Path to lsp_server.py in the workspace."
        }
      }
    }
  },
  "devDependencies": {
    "@types/node": "^16.11.7",
    "@types/vscode": "^1.75.0",
    "typescript": "^4.9.4"
  },
  "dependencies": {
    "vscode-languageclient": "^8.0.2"
  }
}
```

### 2.2. `src/extension.ts` [NEW] [vscode-ts](file:///d:/Source/Private/LearnAI/Docs/extension.ts)
파이썬 백엔드 서버를 자식 프로세스(Child Process)로 띄우고, VSCode 기본 LSP 모듈을 활용해 Stdio를 바인딩하는 TypeScript 클라이언트 소스코드입니다.
```typescript
import * as path from 'path';
import * as vscode from 'vscode';
import {
    LanguageClient,
    LanguageClientOptions,
    ServerOptions,
    TransportKind
} from 'vscode-languageclient/node';

let client: LanguageClient;

export function activate(context: vscode.ExtensionContext) {
    console.log('Activating MISRA C AI Static Analyzer Extension...');

    // 1. Get workspace configurations for python interpreter and server path
    const config = vscode.workspace.getConfiguration('misraAI');
    const pythonPath = config.get<string>('pythonPath') || 'python';
    const serverPath = config.get<string>('serverPath') || 'src/models/lsp_server.py';
    
    // Resolve absolute path of the server script
    const workspaceFolders = vscode.workspace.workspaceFolders;
    if (!workspaceFolders) {
        vscode.window.showErrorMessage('MISRA AI requires an active workspace folder.');
        return;
    }
    const absoluteServerPath = path.join(workspaceFolders[0].uri.fsPath, serverPath);

    // 2. Set server options to run Python stdio backend
    const serverOptions: ServerOptions = {
        command: pythonPath,
        args: [absoluteServerPath],
        options: {
            cwd: workspaceFolders[0].uri.fsPath
        }
    };

    // 3. Set client options to sync C/C++ files and target editor actions
    const clientOptions: LanguageClientOptions = {
        documentSelector: [
            { scheme: 'file', language: 'c' },
            { scheme: 'file', language: 'cpp' }
        ],
        synchronize: {
            fileEvents: vscode.workspace.createFileSystemWatcher('**/*.{c,cpp,cc}')
        }
    };

    // 4. Create and start the LSP client
    client = new LanguageClient(
        'misraAIAnalyzer',
        'MISRA C AI Analyzer Client',
        serverOptions,
        clientOptions
    );

    client.start().then(() => {
        vscode.window.showInformationMessage('MISRA AI Language Server is now active!');
    }).catch((error) => {
        vscode.window.showErrorMessage(`Failed to start MISRA Language Server: ${error}`);
    });
}

export function deactivate(): Thenable<void> | undefined {
    if (!client) {
        return undefined;
    }
    return client.stop();
}
```

---

## 3. 로컬 테스트 및 시제품 빌드 절차

### 3.1. 로컬 개발자 환경 테스트 (Extension Development Host)
1.  **VSCode로 확장 폴더 열기**: `misra-ai-analyzer/` 폴더를 새로운 VSCode 창으로 엽니다.
2.  **의존성 설치 및 컴파일**:
    *   터미널에서 `npm install`을 실행해 라이브러리를 다운로드합니다.
    *   `npm run compile` 또는 `F5` 키를 클릭하면 VSCode 내부의 **디버깅 런타임 호스트(Extension Development Host)** 창이 새롭게 가동됩니다.
3.  **검증 실행**:
    *   새롭게 열린 디버그 VSCode 창에서 C 소스코드 파일(`tests/sample_codes/rule_15_6_violation.c`)을 로드하고 **저장(Ctrl + S)**을 수행합니다.
    *   실시간으로 파이썬 백그라운드 GNN 연산이 가동되며 중괄호가 빠진 조건문 라인에 **노란색 물결선(Diagnostics Warning)**이 정상적으로 렌더링되는지 확인합니다.

### 3.2. 정식 확장 패키징 배포 (`.vsix`)
마켓플레이스에 배포하거나 팀원들에게 로컬 배포 패키지 파일 형태로 직접 제공하기 위해 빌드하는 명령어입니다.
```bash
# 1. vsce 패키징 툴 전역 설치
npm install -g @vscode/vsce

# 2. vsix 파일 패키징 빌드 실행
vsce package
```
위 명령이 실행되면 `misra-ai-analyzer-0.1.0.vsix` 파일이 생성됩니다. 이 파일을 VSCode에서 `Extensions: Install from VSIX...` 메뉴를 통해 원클릭 설치하여 바로 정식 사용이 가능합니다.
