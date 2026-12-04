// 여행지 상세정보 화면 이벤트 처리
// Kakao Maps SDK를 활용한 지도 생성 및 여행지 위치 마커 표시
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

})