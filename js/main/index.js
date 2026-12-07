// 메인페이지 이벤트 처리
document.addEventListener('DOMContentLoaded', function() {

    // 메인페이지 검색 탭 관련 요소 가져오기
    const searchTabs = document.querySelectorAll('.search-tabs button')

    // 현재 선택된 검색 유형
    let searchMode = "travel"

    const mainPlacePanel = document.querySelector('#main-place-panel')
    const mainQuery = document.querySelector('#main-query')
    const searchHelp = document.querySelector('.search-help')

    const searchButton = document.querySelector('.search-entry button')

    // 검색 탭 버튼마다 클릭 이벤트 등록
    searchTabs.forEach(function(tab){
        tab.addEventListener('click',function(){

            // 모든 탭의 is-active 클래스 제거
            // 모든 탭의 aria-selected를 false로 변경
            // 모든 탭의 tabindex를 -1로 변경
            searchTabs.forEach(function(item){
                item.classList.remove('is-active')
                item.setAttribute('aria-selected', 'false')
                item.setAttribute('tabindex', '-1')
            })
        
            // 클릭한 탭에 is-active 클래스 추가
            // 클릭한 탭의 aria-selected를 true로 변경
            // 클릭한 탭의 tabindex를 0으로 변경
            tab.classList.add('is-active')
            tab.setAttribute('aria-selected', 'true')
            tab.setAttribute('tabindex', '0')
        
            // 클릭한 탭의 dataset.tab 값을 searchMode에 저장
            searchMode = tab.dataset.tab
        
            // 검색 패널의 aria-labelledby를 클릭한 탭의 id로 변경  
            mainPlacePanel.setAttribute('aria-labelledby', tab.getAttribute('id'))
        
            // searchMode에 따라 placeholder 및 안내 문구 변경
            if(searchMode == 'travel'){
                mainQuery.setAttribute('placeholder', '보고싶은 여행지를 입력해주세요.')
                searchHelp.textContent = '여행지명이나 지역으로 나에게 맞는 여행지를 찾아보세요.'
            } else if (searchMode == 'reviews'){
                mainQuery.setAttribute('placeholder', '보고싶은 여행 후기 지역을 입력해주세요.')
                searchHelp.textContent = '여행지명이나 지역으로 나에게 맞는 여행지 후기를 찾아보세요.'
            } else if (searchMode == 'plans') {
                mainQuery.setAttribute('placeholder', '보고싶은 여행 계획 지역을 입력해주세요.')
                searchHelp.textContent = '여행지명이나 지역으로 나에게 맞는 여행지 계획을 찾아보세요.'
            } 
        })
    })

    // 메인페이지 검색 처리 함수
    function search(){

        // 검색창에 입력된 검색어 가져오기
        // 앞뒤 공백 제거
        const keyword = encodeURIComponent(mainQuery.value.trim())

        // 이동할 Router 주소를 저장할 변수 선언
        let router = ''

        // 검색 유형별 Query Parameter 이름 설정
        let params = 'keyword'

        // searchMode에 따라 이동할 Router 주소 설정
        // travel  : /travel/list
        // reviews : /board/reviews
        // plans   : /board/plans
        if(searchMode == 'travel') {
            router = '/travel/list'
        } else if (searchMode == 'reviews') {
            router = '/board/reviews'
            params = 'reviews_search'
        } else if (searchMode == 'plans') {
            router = '/board/plans'
            params = 'plans_search'
        }

        // 검색어가 있다면 검색 유형별 파라미터 추가
        // 검색어가 없다면 Router 주소로만 이동
        if (keyword != '') {
            router += `?${params}=${keyword}`
        }

        window.location.href = router
        
    }

    // 검색 버튼 클릭 이벤트 등록
    // search() 함수 실행
    searchButton.addEventListener('click', function(){
        search()
    })

    // 검색 입력창 keydown 이벤트 등록
    // Enter 키를 입력했다면 search() 함수 실행
    mainQuery.addEventListener('keydown', function(event) {

        if(event.isComposing) {
            return
        } 

        if (event.key == 'Enter') {
            search()
        }
    })

    // 메인페이지 인기 여행지 북마크 등록 및 삭제
    async function toggleTravelBookmark(button) {

        // 1. 클릭한 버튼의 여행지 코드 가져오기
        // - dataset.placeCode 활용
        const placeCode = button.dataset.placeCode

        // 2. 현재 북마크 등록 여부 확인
        // - getAttribute('aria-pressed') 활용
        const isBookmark = button.getAttribute('aria-pressed')

        // 3. API 요청에 사용할 변수 선언
        // - router
        // - method
        let router = '/travel/api/bookmark'
        let method = ''

        // 4. 현재 북마크 등록 여부에 따라 분기
        // - 등록 상태 : DELETE, delete Router
        // - 미등록 상태 : POST, add Router
        if(isBookmark == 'true') {
            method = 'DELETE'
            router += '/delete'
        } else if (isBookmark == 'false') {
            method = 'POST'
            router += '/add'
        }

        // 5. Router 주소에 place_code 파라미터 추가
        router += `?place_code=${placeCode}`

        // 6. 중복 클릭 방지를 위한 버튼 비활성화
        button.disabled = true

        try {
            // 7. fetch()를 통해 API 호출
            const response = await fetch(router, {
                method: method
            })

            // 8. 로그인 페이지 리다이렉트 확인
            if(response.redirected) {
                alert('로그인이 필요한 서비스입니다.')
                window.location.href = '/auth/login'
                return
            }

            // 9. JSON 응답 변환
            const result = await response.json()

            // 10. HTTP 응답 상태 확인
            // - 401 : 로그인 안내 및 로그인 페이지 이동
            // - 422 : 다시 시도해주세요.
            // - 그 외 : detail 메시지 활용
            if(!response.ok) {
                if(response.status == 401) {
                    alert('로그인이 필요한 서비스입니다.')
                    window.location.href = '/auth/login'
                    return
                }
                else if(response.status == 422) {
                    throw new Error('다시 시도해주세요.')
                }

                throw new Error(result['detail'])
            }

            // 11. result가 success인지 확인
            // - 실패 시 msg 활용
            if(result['result'] != 'success') {
                throw new Error(result['msg'])
            }

            // 12. 북마크 버튼 상태 변경
            // - 기존 등록 상태라면 false
            // - 기존 미등록 상태라면 true
            if (isBookmark == 'true') {
                button.setAttribute('aria-pressed', 'false')
            } else {
                button.setAttribute('aria-pressed', 'true')
            }

        } catch (error) {
            // 13. 오류 메시지 안내
            console.log(error)
            alert(error.message)

        } finally {

            // 14. 버튼 비활성화 해제
            button.disabled = false

        }
    }

    // 메인페이지 인기 여행지 북마크 초기화
    async function initTravelBookmark() {

        // 1. 인기 여행지 영역 가져오기
        // - .section.popular
        const sectionPopular = document.querySelector('.section.popular')

        // 2. 로그인 여부 가져오기
        // - dataset.isLogin 활용
        const isLogin = sectionPopular.dataset.isLogin

        // 3. 전체 북마크 버튼 가져오기
        // - data-action="travel-bookmark"
        const travelBookmarks = document.querySelectorAll('[data-action="travel-bookmark"]')

        // 4. 북마크 버튼이 없다면 함수 종료
        if(travelBookmarks.length < 1) {
            return
        }

        // 5. 비로그인 상태인 경우
        // - 각 북마크 버튼의 disabled 해제
        // - 클릭 이벤트 등록
        // - 로그인이 필요한 서비스입니다. 안내
        // - /auth/login 페이지로 이동
        // - 함수 종료
        if(isLogin == 'false') {
            travelBookmarks.forEach(function(button){
                button.disabled = false

                button.addEventListener('click', function(){
                    alert('로그인이 필요한 서비스입니다.')
                    window.location.href = '/auth/login'
                    return
                })
            })
        } else {
            // 6. 로그인 상태인 경우
            try {
                // 6-1. 기존 북마크 코드 목록 API 호출
                // GET /travel/api/bookmark/codes
                const response = await fetch('/travel/api/bookmark/codes',{
                    method : 'GET'
                })

                // 6-2. 로그인 페이지로 리다이렉트된 경우 확인
                if(response.redirected) {
                    alert('로그인이 필요한 서비스입니다.')
                    window.location.href = '/auth/login'
                    return
                }

                // 6-3. JSON 응답 변환
                const result = await response.json()
    
                // 6-4. HTTP 응답 상태 확인
                if(!response.ok) {
                    if(response.status == 422) {
                        throw new Error('다시 시도해주세요.')
                    }

                    throw new Error(result['detail'])
                }
    
                // 6-5. result가 success인지 확인
                if(result['result'] != 'success') {
                    throw new Error(result['msg'])
                }
    
                // 6-6. bookmark_codes 가져오기
                const bookmark_codes = result['bookmark_codes']
    
                // 6-7. 전체 북마크 버튼 반복문 순회
                // - dataset.placeCode를 숫자로 변환
                // - bookmark_codes에 해당 코드가 존재하는지 확인
                // - aria-pressed 속성 변경
                // - disabled 해제
                travelBookmarks.forEach(function(button){
                    let placeCode = Number(button.dataset.placeCode)

                    for (let i=0; i<bookmark_codes.length; i++) {
                        if(bookmark_codes[i] == placeCode) {
                            button.setAttribute('aria-pressed', 'true')
                            break
                        }
                    }

                    button.addEventListener('click',function(){
                        toggleTravelBookmark(button)
                    })

                    button.disabled = false
                })
    
            } catch (error) {
                // 7. 북마크 초기화 오류 처리
                // - 콘솔에 오류 출력
                // - 버튼은 비활성화 상태 유지
                console.log(error)

    
            }
        }

    }

    initTravelBookmark()

})