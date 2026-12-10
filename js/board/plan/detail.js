
    // const upvote = document.querySelector('[data-action="upvote"]');
    // const downvote = document.querySelector('[data-action="downvote"]');

    // const board_code = document.querySelector("#board_code")?.value;

    // upvote.addEventListener("click", async function () {
    //   // 추천을 눌렀을 때 발생하는 일들

    //   const data = {
    //     board_code: board_code,
    //   };

    //   try {
    //     const response = await fetch("/recommend", {
    //       method: "POST",
    //       headers: {
    //         "Content-Type": "application/json",
    //       },
    //       body: JSON.stringify(data),
    //     });
    //     const reuslt = await response.json();

    //     if (reuslt.result == "success") {
    //       alert(reuslt.message);
    //       location.reload();
    //     } else {
    //       alert(reuslt.message);
    //     }
    //     // location.href = "/board/free";
    //   } catch (error) {
    //     console.log("추천 처리 시스템 실패인듯?", error);
    //     alert(
    //       "추천 처리가 실패한거같습니다.... 1002-656-781224  우리은행 입금요망",
    //     );
    //   }
    // });
    // // 비추천 수 증가 로직 삽입

    // downvote.addEventListener("click", async function () {
    //   // 추천을 눌렀을 때 발생하는 일들

    //   const data = {
    //     board_code: board_code,
    //   };

    //   try {
    //     const response = await fetch("/bad", {
    //       method: "POST",
    //       headers: {
    //         "Content-Type": "application/json",
    //       },
    //       body: JSON.stringify(data),
    //     });
    //     const reuslt = await response.json();

    //     if (reuslt.result == "success") {
    //       alert(reuslt.message);
    //       location.reload();
    //     } else {
    //       alert(reuslt.message);
    //     }
    //     // location.href = "/board/free";
    //   } catch (error) {
    //     console.log("추천 처리 시스템 실패인듯?", error);
    //     alert(
    //       "추천 처리가 실패한거같습니다.... 1002-656-781224 우리은행 입금요망",
    //     );
    //   }
    // });

   
