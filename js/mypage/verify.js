// 회원정보 수정 전 비밀번호 확인
const passwordForm = document.querySelector('#mypage-password-form')

if (passwordForm) {
    const feedback = document.querySelector('#mypage-password-feedback')

    passwordForm.addEventListener('submit', async (event) => {
        event.preventDefault()

        try {
            const response = await fetch('/mypage/verify/password', {
                method: 'POST',
                body: new FormData(passwordForm)
            })

            const data = await response.json()

            if (data.success === true) {
                window.location.href = data.redirect
            } else {
                feedback.textContent = data.message
            }

        } catch (error) {
            feedback.textContent = '비밀번호 확인에 실패했습니다.'
        }
    })
}
