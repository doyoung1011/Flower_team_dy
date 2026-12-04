// 여행지 목록 화면 이벤트 처리
// 여행지 검색, 검색 조건 초기화 및 북마크 등록·삭제 기능
document.addEventListener('DOMContentLoaded', function() {

    const keyword = document.querySelector('#place-keyword')
    const region = document.querySelector('#region')
    const contentType = document.querySelector('#type')
    const searchBtn = document.querySelector('[data-action="search"]')
    const resetBtn = document.querySelector('[data-action="reset-filter"]')

    function searchTravelList() {

        const keywordValue = keyword.value.trim()
        const regionValue = region.value
        const contentTypeValue = contentType.value
        
        const params = `?keyword=${encodeURIComponent(keywordValue)}`
                + `&region=${encodeURIComponent(regionValue)}`
                + `&content_type=${encodeURIComponent(contentTypeValue)}`
                + `&page=1`

        location.href = '/travel/list' + params

    }

    searchBtn.addEventListener('click',function(){
        searchTravelList()
    })

    resetBtn.addEventListener('click',function(){
        location.href = '/travel/list'
    })

    keyword.addEventListener('keydown', function(e){
        if(e.key == 'Enter') {
            searchTravelList()
        }
    })

    function updateBookmarkButton(bookmarkButton, isBookmarked) {
        // 1. 북마크 버튼 존재 여부 확인
        // - 버튼이 존재하지 않는 경우 return
        if(bookmarkButton == null) {
            return
        }

        // 2. 북마크 등록 여부에 따른 버튼 상태 변경
        // - isBookmarked가 true인 경우
        //   aria-pressed : true
        // - isBookmarked가 false인 경우
        //   aria-pressed : false
        if(isBookmarked) {
            bookmarkButton.setAttribute('aria-pressed', 'true')
        } else {
            bookmarkButton.setAttribute('aria-pressed', 'false')
        }

    }

    async function toggleTravelBookmark(bookmarkButton, placeCode) {
        // 1. 북마크 버튼 존재 여부 확인
        // - 버튼이 존재하지 않으면 return
        if (bookmarkButton == null) {
            return
        }

        // 2. 여행지코드 유효성 확인
        // - 정수가 아니거나 1 미만인 경우 return
        if(!(Number.isInteger(placeCode)) || placeCode < 1){
            return
        }

        // 3. 현재 북마크 등록 여부 확인
        // - aria-pressed 속성값 가져오기
        // - Boolean 타입으로 isBookmarked 변수에 저장
        const isBoolean = bookmarkButton.getAttribute('aria-pressed')
        const isBookmarked = isBoolean == 'true'

        // 4. 북마크 등록 여부에 따른 API 주소 및 Method 결정
        // - 북마크 등록 상태 : 삭제 API, DELETE
        // - 북마크 미등록 상태 : 등록 API, POST
        let bookmark_url
        let bookmark_method

        if(isBookmarked) {
            bookmark_url = '/travel/api/bookmark/delete'
            bookmark_method = 'DELETE'
        } else {
            bookmark_url = '/travel/api/bookmark/add'
            bookmark_method = 'POST'
        }

        // 5. 북마크 버튼 비활성화
        // - API 요청 중 중복 클릭 방지
        bookmarkButton.disabled = true

        // 6. try 블록 생성
        try {
            // 7. fetch()를 활용한 API 요청
            // - 결정한 API 주소 및 Method 사용
            // - place_code를 Query Parameter로 전달
            const response = await fetch(`${bookmark_url}?place_code=${placeCode}`, {
                method: bookmark_method
            })

            // 8. JSON 응답 데이터 변환
            const result = await response.json()

            // 9. HTTP 응답 상태 확인
            // - response.ok가 false인 경우 오류 처리
            if(!response.ok) {
                if(response.status == 422) {
                    throw new Error('다시 시도해주세요.')
                }

                throw new Error(result['detail'])
            }

            // 10. 북마크 등록 및 삭제 결과 확인
            // - result가 success가 아닌 경우 오류 처리
            // - 서버에서 반환한 msg 활용
            if(result['result'] != 'success') {
                throw new Error(result['msg'])
            }

            // 11. updateBookmarkButton() 함수 호출
            // - 기존 북마크 상태의 반대값 전달
            updateBookmarkButton(bookmarkButton, !isBookmarked)

        } catch (error) {
            // 12. catch 블록을 활용한 예외 처리
            // - console.error()를 활용한 오류 출력
            // - alert()를 활용한 오류 메시지 표시
            console.error('오류 : ', error)
            alert(error)

        } finally {
            // 13. finally 블록을 활용한 버튼 활성화
            // - 성공 및 실패 여부와 관계없이 버튼 활성화
            bookmarkButton.disabled = false
        }
    }

    async function initTravelBookmark() {
        // 1. 전체 북마크 버튼 요소 선택
        // - querySelectorAll() 활용
        // - bookmarkButtons 변수에 저장
        const bookmarkButtons = document.querySelectorAll('[data-action="travel-bookmark"]')

        // 2. 북마크 버튼 존재 여부 확인
        // - 북마크 버튼 개수가 0개인 경우 return
        if(bookmarkButtons.length == 0) {
            return
        }

        // 3. try 블록 생성
        try {

            // 4. fetch()를 활용한 회원별 북마크 코드 목록 조회
            // - GET Method 사용
            // - Query Parameter 전달 불필요
            const response = await fetch('/travel/api/bookmark/codes',{
                method: 'GET'
            })

            // 5. JSON 응답 데이터 변환
            const result = await response.json()

            // 6. HTTP 응답 상태 확인
            // - response.ok가 false인 경우 오류 처리
            if(!response.ok) {
                if(response.status == 422) {
                    throw new Error('다시 시도해주세요.')
                }

                throw new Error(result['detail'])
            }

            // 7. 북마크 조회 결과 확인
            // - result가 success인지 확인
            // - bookmark_codes가 배열인지 확인
            // - 정상적인 응답이 아닌 경우 오류 처리
            if(result['result'] != 'success' || !Array.isArray(result['bookmark_codes'])){
                throw new Error('정상적인 응답인지 확인해주세요.')
            }

            // 8. 회원별 북마크 코드 목록 저장
            // - bookmarkCodes 변수에 저장
            const bookmarkCodes = result['bookmark_codes']

            // 9. 전체 북마크 버튼 반복 처리
            for(let i=0; i < bookmarkButtons.length; i++) {
                // 9-1. dataset을 활용하여 여행지코드 가져오기
                let placeCode = bookmarkButtons[i].dataset.placeCode
    
                // 9-2. 여행지코드 유효성 확인
                // - 숫자 타입으로 변환
                // - 정수가 아니거나 1 미만인 경우 해당 버튼 건너뛰기   
                placeCode = Number(placeCode)
    
                if(!(Number.isInteger(placeCode)) || placeCode < 1){
                    continue
                }

                // 9-3. 북마크 등록 여부 확인
                // - bookmarkCodes 배열에 placeCode가 존재하는지 확인
                // - Boolean 타입으로 isBookmarked 변수에 저장
                let isBookmarked = bookmarkCodes.includes(placeCode)
    
                // 9-4. updateBookmarkButton() 함수 호출
                // - 북마크 버튼 및 북마크 등록 여부 전달
                updateBookmarkButton(bookmarkButtons[i], isBookmarked)
    
                // 9-4-1. 북마크 버튼 클릭 이벤트 연결
                // - addEventListener() 활용
                // - 현재 반복 중인 북마크 버튼에 click 이벤트 등록
                // - toggleTravelBookmark() 함수 호출
                // - 현재 북마크 버튼 및 placeCode 전달
                bookmarkButtons[i].addEventListener('click',function(){
                    toggleTravelBookmark(bookmarkButtons[i], placeCode)
                })

                // 9-5. 북마크 버튼 활성화
                bookmarkButtons[i].disabled = false
            }

        } catch(error) {
            // 10. catch 블록을 활용한 예외 처리
            // - console.error()를 활용한 오류 출력
            // - 기존 북마크 버튼 비활성화 상태 유지
            console.error(error)

        }
    }

    // 11. 여행지 목록 페이지 로딩 시 북마크 초기화 함수 호출
    initTravelBookmark()
})