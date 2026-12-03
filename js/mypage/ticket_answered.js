// 문의 답변 완료 예시 화면 연결

// 문의 정보 가져오기
const ticketCode = document.querySelector('[data-ticket-code]').dataset.ticketCode

// 서버 요청
async function postForm(url, values) {
    const formData = new FormData()

    for (const key in values) {
        formData.append(key, values[key])
    }

    const response = await fetch(url, {
        method: 'POST',
        body: formData
    })

    const data = await response.json()

    if (!response.ok) {
        throw new Error(data.message || '요청 처리에 실패했습니다.')
    }

    return data
}

// 문의 삭제
document.querySelector('[data-action="delete-ticket"]')
.addEventListener('click', async () => {

    if (!confirm('문의를 삭제하시겠습니까?')) {
        return
    }

    try {
        const data = await postForm('/mypage/tickets/delete', {
            support_code: ticketCode
        })

        alert(data.message)

        if (data.success) {
            window.location.href = '/mypage/tickets'
        }

    } catch (error) {
        alert(error.message)
    }
})