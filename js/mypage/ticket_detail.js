// 내 문의 상세 화면 이벤트 연결

// 문의 정보 가져오기
const ticketCode = document.querySelector('[data-ticket-code]').dataset.ticketCode
const ticketEdit = document.querySelector('#ticket-edit')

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

// 문의 수정
document.querySelector('[data-action="save-ticket"]')
.addEventListener('click', async () => {

    if (!ticketEdit.value.trim()) {
        alert('문의 내용을 입력해주세요.')
        return
    }

    if (!confirm('문의를 수정하시겠습니까?')) {
        return
    }

    try {
        const data = await postForm('/mypage/tickets/edit', {
            support_code: ticketCode,
            support_content: ticketEdit.value
        })

        alert(data.message)

        if (data.success) {
            window.location.reload()
        }

    } catch (error) {
        alert(error.message)
    }
})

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
