# My Todo

컴퓨터에서 바로 쓰는 개인용 할 일(Todo) 앱. 백엔드는 Python 표준 라이브러리만 쓰고, 데이터는 Supabase(무료 클라우드 Postgres)에 저장합니다.

## 구조

```
server.py          HTTP 서버 + API 라우팅 (정적 파일 + /api/tasks CRUD)
db.py               Supabase REST API(PostgREST) 클라이언트
env.py               .env 로더
.env.example         환경 변수 템플릿 (.env는 git에 올리지 않음)
public/              프런트엔드 (index.html / style.css / app.js)
supabase/schema.sql  Supabase에 실행할 테이블 + RLS 스키마
menubar/             macOS 메뉴바 상주 앱 (SwiftUI, WKWebView로 앱을 감쌈)
start_server.command 서버 기동 스크립트 (menubar 앱/자동 실행에서 사용)
```

## 기능

- 할 일 추가 / 완료 표시 / 삭제
- 마감일 표시 (지난 마감일은 강조 표시)
- 태그(카테고리) — DB 스키마상 지원 (`tags`, `task_tags` 테이블), 현재 UI는 제목+마감일만 노출
- 데이터는 Supabase Postgres에 저장되어 컴퓨터를 꺼도 유지되고, 다른 기기에서도 같은 프로젝트로 접근 가능

## 로컬에서 실행하기

1. [supabase.com](https://supabase.com)에서 무료 프로젝트 생성
2. 프로젝트의 **SQL Editor**에서 [`supabase/schema.sql`](supabase/schema.sql) 실행 (테이블 생성 + RLS 활성화)
3. **Project Settings → API**에서 Project URL과 **service_role(secret) 키**를 확인
4. `.env.example`을 복사해 `.env`로 저장하고 값 채우기:
   ```
   PORT=8000
   SUPABASE_URL=https://YOUR-PROJECT.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=YOUR-SERVICE-ROLE-KEY
   ```
5. 서버 실행:
   ```
   python3 server.py
   ```
6. 브라우저에서 `http://localhost:8000` 접속

pip 설치나 Node.js 없이 Python 3 표준 라이브러리(`http.server`, `urllib`)만으로 동작합니다.

## macOS 메뉴바 앱 (선택)

`menubar/`의 Swift 소스를 컴파일하면 상단 메뉴바에 상주하는 독립 앱이 됩니다(주소창 없는 팝업 창으로 위 웹앱을 그대로 보여줌).

```
cd menubar
swiftc -O -parse-as-library -o MyTodoMenuBar MenuBarApp.swift
```
빌드한 바이너리와 `Info.plist`를 `.app` 번들로 묶어서 `~/Applications`에 넣으면 Launchpad에서 실행할 수 있습니다. 앱 실행 시 서버가 안 떠 있으면 자동으로 기동합니다.

## 보안 설계

- **RLS(행 수준 보안)**를 세 테이블 모두 켜두고 **정책은 추가하지 않았습니다.** 이 앱은 로그인/사용자 구분이 없는 개인용 앱이라 사용자별 정책이 필요 없고, RLS만 켜두면 `anon` 키로는 기본적으로 아무 것도 읽거나 쓸 수 없습니다(default-deny).
- 백엔드(`db.py`)는 **service_role 키**만 사용합니다. Supabase에서 이 키는 RLS를 우회하도록 설계되어 있어서, `.env`를 가진 이 서버만 데이터에 접근할 수 있습니다.
- service_role 키는 `.env`에만 있고 **브라우저로 전달되지 않습니다** — 프런트엔드(`public/app.js`)는 항상 `localhost:8000`만 호출하고, Supabase는 서버(`db.py`)만 직접 호출합니다.
- `.env`, 로그 파일, 컴파일된 바이너리는 `.gitignore`로 제외되어 있습니다.
