// 관리자 여행지 등록 화면 이벤트 처리
// 이미지 미리보기, 첨부파일 제거, 여행지 등록 및 응답 처리
document.addEventListener('DOMContentLoaded', function(){

    const placeImage = document.querySelector('#place-image')
    const imagePreviewArea = document.querySelector('#image-preview-area')
    const imagePreview = document.querySelector('#image-preview')
    const imageName = document.querySelector('#image-name')
    const removeAttachment = document.querySelector('[data-action="remove-attachment"]')

    let imageUrl = ''

    placeImage.addEventListener('change', function(){

        if(imageUrl != ''){
            URL.revokeObjectURL(imageUrl)
            imageUrl = ''
        }

        if(placeImage.files.length == 0){
            imagePreviewArea.hidden = true
            imagePreview.removeAttribute('src')
            imageName.textContent = ''
            return
        }

        const file = placeImage.files[0]

        imageUrl = URL.createObjectURL(file)
        imagePreview.src = imageUrl
        imageName.textContent = file.name
        imagePreviewArea.hidden = false

    })

    removeAttachment.addEventListener('click', function(){

        placeImage.value = ''

        if(imageUrl != ''){
            URL.revokeObjectURL(imageUrl)
            imageUrl = ''
        }

        imagePreview.removeAttribute('src')
        imageName.textContent = ''

        imagePreviewArea.hidden = true

    })

    const savePlace = document.querySelector('[data-action="save-place"]')

    savePlace.addEventListener('click', function(){

        if(!confirm('여행지를 등록하시겠습니까?')){
            return
        }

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

        const data = new FormData()

        data.append('placeTitle', placeTitle.value)
        data.append('placeRegion', placeRegion.value)
        data.append('placeAddr', placeAddr.value)
        data.append('placeContentType', placeContentType.value)
        data.append('placeLongitude', placeLongitude.value)
        data.append('placeLatitude', placeLatitude.value)
        data.append('placeIntro', placeIntro.value)
        data.append('placeInfo', placeInfo.value)
        data.append('placePublic', placePublic.value)

        if(placeImage.files.length > 0){
            data.append('placeFile', placeFile)
        }

        savePlace.disabled = true
        savePlace.textContent = '등록 처리 중...'
        fetch('/admin/travel/add', {
            method: 'POST',
            body: data

        }).then(function(response){
            return response.json().then(function(result){
                
                if(!response.ok) {
                    if (response.status == 422) {
                        savePlace.disabled = false
                        savePlace.textContent = '여행지 등록'

                        throw new Error('필수 입력값 및 입력 형식을 확인해주세요.')
                    }

                    throw new Error(result['detail'])
                }

                return result

            }).then(function(result){

                if(result['result'] == 'success'){
                    savePlace.textContent = '여행지 등록 완료'

                    alert('여행지 등록이 완료되었습니다.')
                    location.href = '/admin/travel'
                }else if(result['result'] == 'partial'){
                    savePlace.textContent = '여행지 등록 완료 (동기화 확인 필요)'
                    
                    alert(result['msg'])
                    location.href = '/admin/travel'
                }else if(result['result'] == 'fail'){
                    savePlace.disabled = false
                    savePlace.textContent = '여행지 등록'

                    alert(result['msg'])
                }
                else{
                    throw new Error('여행지 등록 상태를 확인해주세요.')
                }
            })
        }).catch(function(error){
            if(savePlace.disabled) {

                savePlace.textContent = '등록 상태 확인 필요'
            }
            console.log(error)
            alert(error.message)
        })

    })

})