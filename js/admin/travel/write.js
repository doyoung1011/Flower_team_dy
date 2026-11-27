// 관리자 여행지 등록 화면 이벤트 연결 예정
// 실제 처리·DOM 조작·데이터 요청은 구현하지 않았습니다.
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

        URL.revokeObjectURL(imageUrl)
        imageUrl = ''

        imagePreview.removeAttribute('src')
        imageName.textContent = ''

        imagePreviewArea.hidden = true

    })

    const savePlace = document.querySelector('[data-action="save-place"]')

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

        fetch('/admin/travel/add', {
            method: 'POST',
            body: data

        }).then(function(response){
            return response.json()

        }).then(function(result){

            if(result['result'] == 'success'){
                alert('여행지 등록이 완료되었습니다.')
                location.href = '/admin/travel'
            }else{
                alert(result['msg'])
            }

        })

    })

})