document.addEventListener('DOMContentLoaded', function(){

    const placeImage = document.querySelector('#place-image')
    const imagePreviewArea = document.querySelector('#image-preview-area')
    const imagePreview = document.querySelector('#image-preview')
    const imageName = document.querySelector('#image-name')
    const removeAttachment = document.querySelector('[data-action="remove-attachment"]')

    const savePlace = document.querySelector('[data-action="save-place"]')
    const placeCode = document.querySelector('[data-action="place-code"]')

    let imageUrl = ''

    // 기존 이미지 정보 저장
    const originalImage = imagePreview.getAttribute('src')
    const originalImageName = imageName.textContent.trim()

    // 이미지 삭제 여부
    // 0 : 기존 이미지 유지
    // 1 : 기존 이미지 삭제
    let imageDelete = 0


    // 새로운 이미지 선택 시
    placeImage.addEventListener('change', function(){

        // 이전 미리보기 URL 정리
        if(imageUrl != ''){
            URL.revokeObjectURL(imageUrl)
            imageUrl = ''
        }

        // 선택된 이미지가 없는 경우
        if(placeImage.files.length == 0){

            // 기존 이미지가 있고 삭제하지 않았다면 복원
            if(originalImage != null && imageDelete == 0){

                imagePreview.src = originalImage
                imageName.textContent = originalImageName
                imagePreviewArea.hidden = false

            }else{

                imagePreview.removeAttribute('src')
                imageName.textContent = ''
                imagePreviewArea.hidden = true

            }

            return
        }

        const file = placeImage.files[0]

        // 이미지 임시 URL 생성
        imageUrl = URL.createObjectURL(file)

        // 이미지 미리보기 변경
        imagePreview.src = imageUrl

        // 파일명 변경
        imageName.textContent = file.name

        // 미리보기 영역 표시
        imagePreviewArea.hidden = false

        // 새로운 이미지로 교체
        imageDelete = 0

    })


    // 이미지 삭제 버튼
    removeAttachment.addEventListener('click', function(){

        if(!confirm('이미지를 삭제하시겠습니까?')){
            return
        }

        // 파일 선택 초기화
        placeImage.value = ''

        // 임시 URL 정리
        if(imageUrl != ''){
            URL.revokeObjectURL(imageUrl)
            imageUrl = ''
        }

        // 미리보기 초기화
        imagePreview.removeAttribute('src')
        imageName.textContent = ''
        imagePreviewArea.hidden = true

        // 이미지 삭제 처리
        imageDelete = 1

    })

    // 여행지 수정 저장
    savePlace.addEventListener('click', function(){

        const placeFile = placeImage.files[0]
        const placeTitle = document.querySelector('#place-title')
        const placeRegion = document.querySelector('#place-region')
        const placeAddr = document.querySelector('#place-address')
        const placeContentType = document.querySelector('#place-contenttype')
        const placeLongitude = document.querySelector('#place-longitude')
        const placeLatitude = document.querySelector('#place-latitude')
        const placeIntro = document.querySelector('#place-intro')
        const placeInfo = document.querySelector('#place-info')
        const placePublic = document.querySelector('#admin-place-public')


        // 필수 입력값 확인
        if(placeTitle.value.trim() == ''){
            alert('여행지명을 입력해주세요.')
            placeTitle.focus()
            return
        }

        if(placeRegion.value.trim() == ''){
            alert('지역을 입력해주세요.')
            placeRegion.focus()
            return
        }

        if(!confirm('여행지 정보를 수정하시겠습니까?')){
            return
        }

        const data = new FormData()

        data.append('placeCode', placeCode.value)
        data.append('placeTitle', placeTitle.value)
        data.append('placeRegion', placeRegion.value)
        data.append('placeAddr', placeAddr.value)
        data.append('placeContentType', placeContentType.value)
        data.append('placeLongitude', placeLongitude.value)
        data.append('placeLatitude', placeLatitude.value)
        data.append('placeIntro', placeIntro.value)
        data.append('placeInfo', placeInfo.value)
        data.append('placePublic', placePublic.value)

        // 이미지 삭제 여부 전달
        data.append('imageDelete', imageDelete)

        // 새로운 이미지가 선택된 경우
        if(placeImage.files.length > 0){
            data.append('placeFile', placeFile)
        }

        savePlace.disabled = true
        savePlace.textContent = '수정 처리 중...'

        fetch('/admin/travel/edit/done', {
            method: 'POST',
            body: data

        }).then(function(response){
            return response.json().then(function(result){

                if(!response.ok) {
                    if (response.status == 422) {
                        savePlace.disabled = false
                        savePlace.textContent = '여행지 수정'

                        throw new Error('필수 입력값 및 입력 형식을 확인해주세요.')
                    }

                    throw new Error(result['detail'])
                }

                return result

            }).then(function(result){

                if(result['result'] == 'success'){
                    savePlace.textContent = '여행지 수정 완료'

                    alert(result['msg'])
                    location.href = `/admin/travel/detail?place_code=${placeCode.value}`
                }else if(result['result'] == 'partial'){
                    savePlace.textContent = '여행지 수정 완료 (동기화 확인 필요)'
                    
                    alert(result['msg'])
                    location.href = `/admin/travel/detail?place_code=${placeCode.value}`
                }else if(result['result'] == 'fail'){
                    savePlace.disabled = false
                    savePlace.textContent = '여행지 수정'

                    alert(result['msg'])
                }
                else{
                    throw new Error('여행지 수정 상태를 확인해주세요.')
                }
            })
        }).catch(function(error){
            if(savePlace.disabled) {

                savePlace.textContent = '수정 상태 확인 필요'
            }
            console.log(error)
            alert(error.message)
        })

    })

})