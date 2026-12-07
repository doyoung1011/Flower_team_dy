// 여행 완료 버튼 가져오기
const completeButtons = document.querySelectorAll(
    '[data-action="complete-travel"]'
)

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

// 여행 완료 처리
for (const button of completeButtons) {

    button.addEventListener('click', async () => {

        const planCode = button.dataset.planCode

        if (!confirm('여행을 완료 처리하시겠습니까?')) {
            return
        }

        try {
            const data = await postForm('/mypage/plans/complete', {
                plan_code: planCode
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