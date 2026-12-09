// 랜덤 닉네임 변경
const randomNicknameButton = document.querySelector('#random-nickname')

if (randomNicknameButton) {
    randomNicknameButton.addEventListener('click', async () => {

        randomNicknameButton.disabled = true

        try {
            const response = await fetch('/mypage/nickname/random', {
                method: 'POST'
            })

            const data = await response.json()

            if (data.success) {
                alert('새로운 닉네임: ' + data.nickname)
                window.location.reload()
            } else {
                alert(data.message)
            }

        } catch (error) {
            console.error(error)
            alert('닉네임 변경에 실패했습니다.')
        } finally {
            randomNicknameButton.disabled = false
        }
    })
}