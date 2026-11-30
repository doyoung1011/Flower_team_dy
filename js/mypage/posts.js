// 마이페이지 · 게시글 관리 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
document.querySelectorAll('[data-visibility-form]').forEach((form) => {
    form.addEventListener('submit', (event) => {
        if (!confirm('게시글의 공개 상태를 변경하시겠습니까?')) {
            event.preventDefault()
        }
    })
})