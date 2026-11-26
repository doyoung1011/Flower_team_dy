// 로그인 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.


const loginForm = document.querySelector('#login-form')
const loginError = document.querySelector('#login-error')

loginForm.addEventListener('submit', async function(event){
    event.preventDefault()
    loginError.textContent = ''

    try {
        const formData = new FormData(loginForm)

        // FastAPI 로그인 API에 POST 요청
        const response = await fetch('/auth/login', {
            method: "POST",
            body: formData
        })

        // 서버에서 반환한 JSON 데이터 읽기
        const data = await response.json();

        // 로그인 실패
        if (!data.success) {
            loginError.textContent = data.message
            return
        }

        // 로그인 성공
        window.location.href = data.redirect

    } catch (error) {
        // 네트워크 문제 또는 예상하지 못한 응답
        loginError.textContent = "로그인 처리 중 오류가 발생했습니다."
        console.error(error)
    }
})