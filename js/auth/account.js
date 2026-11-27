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
    signupForm.addEventListener('submit', async (event) => {
        // form 기본 제출 방지
        event.preventDefault()

        const password = document.getElementById('signup-pw').value
        const confirmation = document.getElementById('signup-pw-confirm').value

        // 이전 오류 메시지 초기화
        signupFeedback.textContent = ''
        signupFeedback.hidden = true

        // 필수 약관 동의 여부 확인
        if (sessionStorage.getItem('flower_signup_terms') !== 'accepted') {
            event.preventDefault()
            signupFeedback.textContent = '필수 약관에 먼저 동의해 주세요.'
            signupFeedback.hidden = false
            return
        }

        // 비밀번호 일치 여부 확인
        if (password !== confirmation) {
            event.preventDefault()
            signupFeedback.textContent = '비밀번호가 일치하지 않습니다.'
            signupFeedback.hidden = false
            return
        }

        try {

            // form 내부 입력값 수집
            const formData = new FormData(signupForm)

            // 서버에 회원가입 요청
            const response = await fetch('/auth/account', {
                method: 'POST',
                body: formData
            })

            // 서버의 JSON 응답 받기
            const data = await response.json()

            // 회원가입 실패
            if (!response.ok || !data.success) {
                signupFeedback.textContent =
                    data.message || '회원가입에 실패했습니다.'

                signupFeedback.hidden = false
                return
            }

            // 회원가입 성공 시 약관 동의 기록 삭제
            sessionStorage.removeItem('flower_signup_terms')

            // 로그인 페이지 이동
            window.location.href = data.redirect

        } catch (error) {

            // 서버 통신 오류
            signupFeedback.textContent =
                '회원가입 처리 중 오류가 발생했습니다.'

            signupFeedback.hidden = false

            console.error(error)
        }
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

        const data = await response.json()

        if (signupId.value.trim() !== userId) {
            return
        }

        if (data.success) {
            availableMessage.textContent = data.message
            availableMessage.hidden = false
        }

        else {
            unavailableMessage.textContent = data.message
            unavailableMessage.hidden = false
        }
    } catch (error) {

        // 서버 통신 오류
        unavailableMessage.textContent = '중복 확인 중 오류가 발생했습니다.'
        unavailableMessage.hidden = false

        console.error(error)
    }
})