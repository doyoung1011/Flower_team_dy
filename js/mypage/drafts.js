// 마이페이지 · 임시저장 글 화면 이벤트 연결 예정
const deleteButtons = document.querySelectorAll('[data-action="delete-draft"]')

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

// 임시저장 글 삭제
for (const button of deleteButtons) {

    button.addEventListener('click', async () => {

        const draftCode = button.dataset.draftCode

        if (!confirm('임시저장 글을 삭제하시겠습니까?')) {
            return
        }

        try {
            const data = await postForm('/mypage/drafts/delete', {
                board_draft_code: draftCode
            })

            alert(data.message)

            if (data.success) {
                window.location.reload()
            }

        } catch (error) {
            alert(error.message)
        }
    })
}

