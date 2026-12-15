// 공유된 여행 일정 상세 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.



document.addEventListener('DOMContentLoaded', function () {
    // 그럴려면 북마크 버튼 부터 찾아야되니까

    const bookmark = document.querySelector('[data-action="bookmark"]')
    // 생각 해보니까 board_code를 안가져왔으니까

    const board_code = document.querySelector('#board_code').value

    console.log('북마크 버튼:', bookmark)
    console.log('board_code가 찍히니?', board_code)

    // 그리고 나서 fetch로 보낼꺼임 

    // 데이터를 담겠죠
    bookmark.addEventListener('click', async function () {
        const data = {
            board_code: board_code

        }
        //  fetch로 데이터를 보내기 슛,~
        try {
            const response = await fetch('/plan/bookmark', {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(data)
            })
            const result = await response.json()

            if (result.result == 'success') {
            
                // '등록'이 포함되있는지 확인후 변경
                if (bookmark.textContent.includes('등록')) {
                    bookmark.textContent = '★ 북마크 해제'
                }
                else {
                    bookmark.textContent = '☆ 북마크 등록'
                }



            }
            else {
                alert('실패')
            }
        }
        catch (error) {
            console.log('에러발생')
        }
    })
    


})