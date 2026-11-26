// 회원가입 · 계정 정보 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
const signupForm = document.querySelector('#signup-form')
const signupFeedback = document.querySelector('#signup-feedback')

if (signupForm) {
    signupForm.addEventListener('submit', (event) => {
        const password = document.getElementById('signup-pw').value
        const confirmation = document.getElementById('signup-pw-confirm').value

        signupFeedback.textContent = ''
        signupFeedback.hidden = true

        if (sessionStorage.getItem('flower_signup_terms') !== 'accepted') {
            event.preventDefault()
            signupFeedback.textContent = '필수 약관에 먼저 동의해 주세요.'
            signupFeedback.hidden = false
            return
        }

        if (password !== confirmation) {
            event.preventDefault()
            signupFeedback.textContent = '비밀번호와 비밀번호 확인이 일치하지 않습니다.'
            signupFeedback.hidden = false
            return
        }

        signupFeedback.hidden = true
    })
}