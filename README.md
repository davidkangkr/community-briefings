# community-briefings

히포크라테스의 친구들 회원을 위한 해외 소식 브리핑(HTML) 모음입니다.
이메일·Substack으로 들어오는 글 중 커뮤니티에서 읽어볼 만한 것을 3분 분량으로 정리합니다.

## 파일명 규칙

```
briefings/YYYY-MM-DD_author_topic.html
```

- **날짜**: 원문 발행일
- **author**: 저자 slug (소문자, 하이픈) — `marik`, `ben-fen`, `mclelland`, `hope`
- **topic**: 주제를 영어 소문자·하이픈으로

## 새 브리핑 추가

1. 위 규칙대로 이름을 붙여 `briefings/`에 넣기
2. HTML `<head>`에 한 줄 요약과 키워드를 넣기:
   `<meta name="description" content="...">`, `<meta name="keywords" content="키워드1, 키워드2">`
3. 새 저자라면 `build_index.py`의 `AUTHORS`에 한 줄 추가
4. `python build_index.py` 실행 → `index.html` 갱신
5. commit & push

> 교육·정보 목적의 요약이며 의학적 조언이 아닙니다.
