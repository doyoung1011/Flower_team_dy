const editForm = document.querySelector('#plan-edit-form')

const startInput = document.querySelector('#schedule-start')
const endInput = document.querySelector('#schedule-end')

editForm.addEventListener('submit', async (event) => {
    event.preventDefault()

    // 일정 수정 시 시간 검사
    if (startInput && endInput) {

        if (endInput.value && !startInput.value) {
            alert('방문 시작일시를 입력해주세요.')
            return
        }

        if (
            startInput.value &&
            endInput.value &&
            startInput.value > endInput.value
        ) {
            alert('종료일시는 시작일시보다 빠를 수 없습니다.')
            return
        }
    }

    if (!confirm('여행계획을 수정하시겠습니까?')) {
        return
    }

    const formData = new FormData(editForm)

    try {
        const response = await fetch('/mypage/plans/edit', {
            method: 'POST',
            body: formData
        })

        const result = await response.json()

        alert(result.message || '요청 처리에 실패했습니다.')

        if (result.success) {
            window.location.reload()
        }

    } catch (error) {
        console.error(error)
        alert('여행계획 수정 중 오류가 발생했습니다.')
    }
})