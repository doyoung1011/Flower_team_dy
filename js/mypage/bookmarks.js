// 마이페이지 · 북마크 화면 이벤트 연결


// 북마크 해제 버튼 가져오기
const removeButtons = document.querySelectorAll('[data-action="remove-bookmark"]')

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

// 북마크 해제
for (const button of removeButtons) {

    button.addEventListener('click', async () => {

        const bookmarkCode = button.dataset.bookmarkCode
        const bookmarkType = button.dataset.bookmarkType
        const placeCode = button.dataset.targetCode

        if (!confirm('북마크를 해제하시겠습니까?')) {
            return
        }

        try {

            // 여행지 북마크 해제
            if (bookmarkType == 'place') {

                const response = await fetch(
                    `/travel/api/bookmark/delete?place_code=${placeCode}`, {
                        method: 'DELETE'
                    }
                )

                const result = await response.json()

                if (!response.ok) {
                    if (response.status == 422) {
                        throw new Error('다시 시도해주세요.')
                    }

                    throw new Error(result['detail'])
                }

                if (result['result'] != 'success') {
                    throw new Error(result['msg'])
                }

                alert(result['msg'])
                window.location.reload()

            // 게시글 북마크 해제
            } else {

                const data = await postForm('/mypage/bookmarks/delete', {
                    bookmark_code: bookmarkCode,
                    bookmark_type: bookmarkType
                })

                alert(data.message)

                if (data.success) {
                    window.location.reload()
                }
            }

        } catch (error) {
            alert(error.message)
        }
    })
}
