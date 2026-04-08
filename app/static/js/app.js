document.addEventListener("DOMContentLoaded", function(){

// Submit button loading animation
document.querySelectorAll(".ai-form").forEach(form => {

form.addEventListener("submit", function(){

const btn = form.querySelector(".submit-btn");

if(btn){
btn.classList.add("loading");
}

});

});

});