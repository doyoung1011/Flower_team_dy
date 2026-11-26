// 회원가입 · 계정 정보 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
const signupForm = document.querySelector('#signup-form')
const signupFeedback = document.querySelector('#signup-feedback')
const signupId = document.querySelector('#signup-id')
const checkIdButton = document.querySelector('[data-action="check-username"]')
const signupIdFeedback = document.querySelector('#signup-id-feedback')
const availableMessage = signupIdFeedback.querySelector('[data-state="available"]')
const unavailableMessage = signupIdFeedback.querySelector('[data-state="unavailable"]')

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

// 아이디 중복 확인 버튼 클릭 이벤트
checkIdButton.addEventListener('click', async () => {
    const userId = signupId.value.trim()

    availableMessage.hidden = true
    unavailableMessage.hidden = true

    if (!userId) {
        unavailableMessage.textContent = '아이디를 입력해주세요'
        unavailableMessage.hidden = false
        return
    }

    try {
        const params = new URLSearchParams({user_id: userId})
        const response = await fetch(`/auth/check-id?${params}`)
        if (!response.ok) {
            throw new Error('아이디 중복 확인 요청 실패')
        }
    } catch (error) {

        // 서버 통신 오류
        unavailableMessage.textContent = '중복 확인 중 오류가 발생했습니다.'
        unavailableMessage.hidden = false

        console.error(error)
    }
})