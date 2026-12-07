// 여행지 상세정보 화면 이벤트 처리
// Kakao Maps SDK를 활용한 지도 생성 및 여행지 위치 마커 표시
// 여행지 북마크 등록 여부 조회 및 등록·삭제 기능
document.addEventListener('DOMContentLoaded', function() {

    function initTravelMap() {
        // 1. 지도 출력 영역 선택
        const travelMap = document.querySelector('#travel-map')

        // 2. 지도 출력 영역이 존재하지 않으면 함수 종료
        if(travelMap == null) {
            return
        }

        // 3. dataset을 활용하여 위도 가져오기
        const latitude = travelMap.dataset.latitude
        // 4. dataset을 활용하여 경도 가져오기
        const longitude = travelMap.dataset.longitude
        // 5. dataset을 활용하여 여행지명 가져오기
        const title = travelMap.dataset.title

        // 5-1. 위도 또는 경도가 존재하지 않는 경우 예외 처리
        // - undefined
        // - 빈 문자열 또는 공백
        // - 'None' 문자열
        // - 안내 메시지 표시 및 함수 종료
        if((!latitude || !latitude.trim() || latitude == 'None') 
            || (!longitude || !longitude.trim() || longitude == 'None')){
            travelMap.textContent = '등록된 여행지 위치정보가 없습니다.'
            travelMap.classList.add('travel-map--empty')
            return
        }

        // 6. 위도와 경도를 숫자 타입으로 변환
        const latitude_num = Number(latitude)
        const longitude_num = Number(longitude)

        // 6-1. 위도 및 경도 숫자 유효성 검증
        // - 유한한 숫자인지 확인
        // - 위도 범위 : -90 ~ 90
        // - 경도 범위 : -180 ~ 180
        // - 유효하지 않은 경우 안내 메시지 표시 및 함수 종료
        if((!Number.isFinite(latitude_num) || !(latitude_num >= -90 && latitude_num <= 90))
            || (!Number.isFinite(longitude_num) || !(longitude_num >= -180 && longitude_num <= 180))){
            travelMap.textContent = '유효하지 않은 여행지 위치정보입니다.'
            travelMap.classList.add('travel-map--empty')
            return
        }

        // 6-2. Kakao Maps SDK 로딩 여부 확인
        // - kakao 객체가 존재하는지 확인
        // - kakao.maps 객체가 존재하는지 확인
        // - Map, LatLng, Marker 생성자의 함수 타입 확인
        // - 유효하지 않은 경우 안내 메시지 표시 및 함수 종료
        if(typeof kakao == 'undefined' || !kakao || 
            typeof kakao.maps == 'undefined' || !kakao.maps ||
            typeof kakao.maps.Map !== 'function' ||
            typeof kakao.maps.LatLng !== 'function' ||
            typeof kakao.maps.Marker !== 'function' 
        ){
            travelMap.textContent = '지도 정보를 불러올 수 없습니다. 잠시 후 다시 시도해주세요.'
            travelMap.classList.add('travel-map--empty')
            return
        }

        // 7. 카카오 지도 중심 좌표 생성
        const geo_location = new kakao.maps.LatLng(latitude_num, longitude_num)

        // 8. 카카오 지도 옵션 객체 생성
        // - center : 지도 중심 좌표
        // - level : 지도 확대·축소 레벨
        const options = {
            center: geo_location,
            level: 3
        }

        // 9. 카카오 지도 생성
        const kakaoMap = new kakao.maps.Map(travelMap, options)

        // 10. 여행지 위치 마커 객체 생성
        // - position : 마커가 표시될 좌표
        // - title : 마커에 마우스를 올렸을 때 표시할 여행지명
        const kakaoMarker = new kakao.maps.Marker({
            position: geo_location,
            title: title
        })

        // 11. 생성한 마커를 카카오 지도에 표시
        kakaoMarker.setMap(kakaoMap)
    }

    // 12. 여행지 상세 페이지 로딩 시 지도 생성 함수 호출
    initTravelMap()

    function updateBookmarkButton(bookmarkButton, isBookmarked) {
        // 1. 북마크 버튼 존재 여부 확인
        // - 버튼이 존재하지 않는 경우 return
        if (bookmarkButton == null) {
            return
        }

        // 2. 북마크 등록 여부에 따른 버튼 상태 변경
        // - isBookmarked가 true인 경우
        //   버튼 문구 : 북마크 해제
        //   aria-pressed : true
        // - isBookmarked가 false인 경우
        //   버튼 문구 : 북마크
        //   aria-pressed : false
        if (isBookmarked) {
            bookmarkButton.textContent = '북마크 해제'
            bookmarkButton.setAttribute('aria-pressed', 'true')
        } else {
            bookmarkButton.textContent = '북마크'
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
        // 1. 북마크 버튼 요소 선택
        const bookmarkButton = document.querySelector('[data-action="travel-bookmark"]')

        // 2. 여행지코드 hidden input 요소 선택
        const hiddenCode = document.querySelector('[data-action="place-code"]')

        // 3. 요소 존재 여부 확인
        // - 두 요소 중 하나라도 존재하지 않으면 return
        if(bookmarkButton == null || hiddenCode == null) {
            return
        }

        // 4. 여행지코드 가져오기
        let placeCode = hiddenCode.value

        // 5. 여행지코드 유효성 확인
        // - 숫자 타입으로 변환
        // - 정수가 아니거나 1 미만인 경우 return
        placeCode = Number(placeCode)

        if(!(Number.isInteger(placeCode)) || placeCode < 1){
            return
        }

        // 6. try 블록 생성
        try {
            // 7. fetch()를 활용한 북마크 등록 여부 조회
            // - GET Method 사용
            // - place_code를 Query Parameter로 전달
            const response = await fetch(`/travel/api/bookmark/status?place_code=${placeCode}`, {
                method: 'GET'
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
            
            // 10. 북마크 조회 결과 확인
            // - result가 success인지 확인
            // - is_bookmarked가 Boolean 타입인지 확인
            // - 정상적인 응답이 아닌 경우 오류 처리
            if(!(result['result'] == 'success') || typeof result['is_bookmarked'] != 'boolean') {
                throw new Error('정상적인 응답인지 확인해주세요.')
            }
    
            // 11. updateBookmarkButton() 함수 호출
            // - 북마크 버튼 및 북마크 등록 여부 전달
            updateBookmarkButton(bookmarkButton, result['is_bookmarked'])
    
            // 11-1. 북마크 버튼 클릭 이벤트 연결
            // - addEventListener() 활용
            // - click 이벤트 등록
            // - toggleTravelBookmark() 함수 호출
            // - bookmarkButton 및 placeCode 전달
            bookmarkButton.addEventListener('click', function(){
                toggleTravelBookmark(bookmarkButton, placeCode)
            })

            // 12. 북마크 버튼 활성화
            bookmarkButton.disabled = false

        } catch (error){
            // 13. catch 블록을 활용한 예외 처리
            // - console.error()를 활용한 오류 출력
            // - 북마크 버튼 비활성화 유지
            // - 버튼 문구 : 북마크 조회 실패
            console.error('오류 : ', error)
            bookmarkButton.disabled = true
            bookmarkButton.textContent = '북마크 조회 실패'
        }
    }

    // 14. 여행지 상세 페이지 로딩 시 북마크 초기화 함수 호출
    initTravelBookmark()
})