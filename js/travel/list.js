// 여행지 목록 화면 이벤트 처리
// 여행지 검색, 검색 조건 초기화 및 북마크 등록·삭제 기능
document.addEventListener('DOMContentLoaded', function() {

    // 1. 시군구 선택 요소 가져오기
    // - HTML id : district
    const district = document.querySelector('#district')

    // 2. 정렬 선택 요소 가져오기
    // - HTML id : sort
    const sort = document.querySelector('#sort')

    const keyword = document.querySelector('#place-keyword')
    const region = document.querySelector('#region')
    const contentType = document.querySelector('#type')
    const searchBtn = document.querySelector('[data-action="search"]')
    const resetBtn = document.querySelector('[data-action="reset-filter"]')

    // 시군구 목록 조회 요청 번호
    // - 변수명 : districtRequestId
    // - 초기값 : 0
    // - 값이 변경되므로 let 활용
    let districtRequestId = 0

    // 지역별 시군구 목록 조회 함수
    async function loadTravelDistricts(regionValue, selectedDistrict = '') {
        // 0-1. districtRequestId 값을 1 증가
        districtRequestId += 1

        // 0-2. 현재 요청 번호를 별도 변수에 저장
        // - 변수명 : currentRequestId
        // - const 활용
        const currentRequestId = districtRequestId

        // 1. 기존 시군구 option 초기화
        // - district.innerHTML 활용
        // - 전체 시군구 option만 남도록 구성
        district.innerHTML = `
            <option value="">전체 시군구</option>
        `

        // 2. 시군구 선택 항목 비활성화
        // - district.disabled 활용
        district.disabled = true

        // 3. 지역이 선택되지 않은 경우
        // - regionValue가 빈 문자열인지 확인
        // - return으로 함수 종료
        if(regionValue.trim() == '') {
            return
        }

        // 4. 시군구 목록 API 호출
        try {
            // 4-1. fetch()를 활용하여 GET 요청
            // - await 활용
            // - region 매개변수에 regionValue 전달
            // - encodeURIComponent() 활용
            // - 응답을 response 변수에 저장

            const encodedRegion  = encodeURIComponent(regionValue)

            const response = await fetch(`/travel/api/districts?region=${encodedRegion }`, {
                method: 'GET'
            })

            // 현재 요청이 최신 요청인지 확인
            // - currentRequestId와 districtRequestId 비교
            // - 서로 다른 경우 return
            if(currentRequestId != districtRequestId) {
                return
            }

            // 4-2. 응답 상태 확인
            // - response.ok 활용
            // - 정상 응답이 아닌 경우 alert() 출력 후 return
            if(!response.ok) {
                // if(response.status == 422) {
                //     throw new Error('다시 시도해주세요.')
                // }

                // throw new Error(result['detail'])
                alert('다시 시도해주세요.')
                return
            }

            // 4-3. 응답 데이터를 JSON으로 변환
            // - await와 response.json() 활용
            // - data 변수에 저장
            const data = await response.json()

            if(currentRequestId != districtRequestId) {
                return
            }

            // 4-4. 응답 데이터 확인
            // - console.log() 활용
            console.log('응답 데이터 : ', data)

            // 5. 시군구 option 생성

            // 5-1. 응답 결과 검증
            // - data.result가 'success'인지 확인
            // - 정상 결과가 아닌 경우 alert() 후 return
            if (data.result != 'success' || !Array.isArray(data.districts)) {
                alert('오류가 발생했습니다.')
                return
            }

            // 5-2. 시군구 목록 반복문 작성
            // - data.districts 활용
            // - for...of 반복문 활용
            for (const district_data of data.districts) {

                // 5-3. option 태그 생성
                // - document.createElement() 활용
                const option = document.createElement('option')
    
                // 5-4. option의 value 설정
                // - district_code 활용
                option.value = district_data.district_code
    
                // 5-5. option의 표시 이름 설정
                // - district_name 활용
                // - textContent 활용
                option.textContent = district_data.district_name
    
                // 5-6. 생성한 option을 시군구 select에 추가
                // - district.appendChild() 활용
                district.appendChild(option)
            }


            // 5-7. 시군구 선택 항목 활성화
            // - district.disabled 활용
            // - 시군구 목록이 존재하는 경우에만 활성화
            if(data.districts.length > 0) {
                district.disabled = false
            }

            // 6. 기존 시군구 선택값 복원

            // 6-1. selectedDistrict가 빈 문자열이 아닌지 확인
            if (selectedDistrict != '') {
                // 6-2. district.value에 selectedDistrict 값 전달
                district.value = selectedDistrict
    
                // 6-3. 일치하는 option이 없는 경우
                // - district.value가 빈 문자열인지 확인
                // - 전체 시군구 상태 유지
                if(district.value == '') {
                    district.value = ''
                }
            }

        } catch (error) {
            // 현재 요청이 최신 요청인지 확인
            // - currentRequestId와 districtRequestId 비교
            // - 서로 다른 경우 return
            if(currentRequestId != districtRequestId) {
                return
            }

            // API 호출 중 오류 발생 시 console.log() 출력
            console.log('오류 발생 : ', error)

            // 7-1. 사용자에게 시군구 조회 실패 안내
            // - alert() 활용
            alert('시군구 조회에 실패하였습니다.')

            // 7-2. 시군구 선택 항목 초기화
            // - 전체 시군구 option만 유지
            district.innerHTML = `
                <option value="">전체 시군구</option>
            `
            // 7-3. 시군구 선택 항목 비활성화
            district.disabled = true
        }
    }

    function searchTravelList() {

        const keywordValue = keyword.value.trim()
        const regionValue = region.value

        // 1. 현재 선택된 시군구 코드 가져오기
        // - district.value 활용
        // - districtValue 변수에 저장
        const districtValue = district.value.trim()

        const contentTypeValue = contentType.value
        
        // 2. 현재 선택된 정렬 기준 가져오기
        // - sort.value 활용
        // - sortValue 변수에 저장
        const sortValue = sort.value.trim()

        const params = `?keyword=${encodeURIComponent(keywordValue)}`
                + `&region=${encodeURIComponent(regionValue)}`
                + `&district=${encodeURIComponent(districtValue)}`
                + `&content_type=${encodeURIComponent(contentTypeValue)}`
                + `&sort=${encodeURIComponent(sortValue)}`
                + `&page=1`

        location.href = '/travel/list' + params

    }
    
    // 시도 변경 시 시군구 목록 조회 이벤트

    // 1. region 요소에 addEventListener() 등록
    // - 이벤트 종류 : change
    // - 기존 searchBtn 이벤트 등록 방식 참고
    region.addEventListener('change',function(){

        // 2. 현재 선택된 시도명 가져오기
        // - region.value 활용
        // - regionValue 변수에 저장
        const regionValue = region.value

        // 3. loadTravelDistricts() 함수 호출
        // - 첫 번째 매개변수에 regionValue 전달
        // - 두 번째 매개변수는 전달하지 않음
        loadTravelDistricts(regionValue)
        
    })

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

    // 여행지 목록 페이지 로딩 시 시군구 초기화

    // 1. 현재 선택된 시도명 가져오기
    // - region.value 활용
    // - regionValue 변수에 저장
    const regionValue = region.value

    // 2. 기존 시군구 선택값 가져오기
    // - district.dataset.selectedDistrict 활용
    // - selectedDistrict 변수에 저장
    const selectedDistrict = district.dataset.selectedDistrict

    // 3. loadTravelDistricts() 함수 호출
    // - 첫 번째 매개변수 : regionValue
    // - 두 번째 매개변수 : selectedDistrict
    loadTravelDistricts(regionValue, selectedDistrict)

    // 11. 여행지 목록 페이지 로딩 시 북마크 초기화 함수 호출
    initTravelBookmark()
})