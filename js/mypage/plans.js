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

// 선택한 여행계획 관리
const targetPlan = document.querySelector('#target-plan')
const detailPlanButton = document.querySelector('[data-action="detail-plan"]')
const historyPlanButton = document.querySelector('[data-action="history-plan"]')

// 선택한 여행계획 상세 조회
detailPlanButton.addEventListener('click', () => {
    const planCode = targetPlan.value

    if (!planCode) {
        alert('여행계획을 선택해주세요.')
        return
    }

    window.location.href = '/mypage/plans/detail?plan_code=' + planCode
})

// 선택한 여행계획 변경이력 조회
historyPlanButton.addEventListener('click', () => {
    const planCode = targetPlan.value

    if (!planCode) {
        alert('여행계획을 선택해주세요.')
        return
    }

    window.location.href = '/mypage/history?plan_code=' + planCode
})

// 선택한 여행계획 삭제 이벤트 추가
const deletePlanButton = document.querySelector('[data-action="delete-plan"]')

deletePlanButton.addEventListener('click', async () => {
    const planCode = targetPlan.value

    if (!planCode) {
        alert('여행계획을 선택해주세요.')
        return
    }

    if (!confirm('여행계획과 변경 이력을 삭제하시겠습니까?')) {
        return
    }

    const formData = new FormData()
    formData.append('plan_code', planCode)

    try {
        const response = await fetch('/mypage/plans/delete', {
            method: 'POST',
            body: formData
        })

        const result = await response.json()

        alert(result.message)

        if (result.success) {
            window.location.reload()
        }

    } catch (error) {
        console.error(error)
        alert('여행계획 삭제 중 오류가 발생했습니다.')
    }
})