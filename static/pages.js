(() => {
  "use strict";
  const $ = s => document.querySelector(s);
  const main = $("main");
  if (!window.EnglishCourse) {
    main.textContent = "The lesson files did not load. Please refresh this page.";
    return;
  }
  const {groups, rows, words, questions} = window.EnglishCourse;
  const topics = [
    ["The 8 parts of speech (word types)", ["speech","nouns","descriptions"]],
    ["Verb tenses & moods", ["tenses","moods","voice","conditionals"]],
    ["Sentence structure (syntax)", ["syntax","speech-report"]],
    ["Mechanics & word formation", ["mechanics","formation","relationships"]],
  ];
  const reviews = window.grammarReviews.map(({checks, ...review})=>{
    const id="review-"+review.key;
    const test=checks.map(([prompt,key,alternative,why],index)=>{
      const qid=id+"-"+index;
      questions[qid]={prompt,keys:[key],choices:[key,alternative],why};
      return qid;
    });
    return {...review,id,skill:"grammar",kind:"Review",lesson:true,topic:review.deck,test};
  });
  rows.push(...reviews);
  const cardSources = [...reviews];
  for(const guide of rows.filter(r=>r.cards)){
    const deck=`${guide.level} · ${guide.title}`;
    window.grammarCards[deck]=guide.cards;
    cardSources.push({...guide,deck,key:guide.id});
  }
  const lessons = rows.filter(r => r.lesson);
  const skills = groups[1][1];
  const levels = ["A1","A2","B1","B2","C1","C2"];
  const storageKey = "pyaochi.English.progress.v1";
  const state = {name:"",level:"A1",goal:30,done:{},scores:{},drafts:{}};
  const unavailable = () => $("#storage").textContent = "Storage unavailable. Changes will be lost when you reload.";
  try { Object.assign(state, JSON.parse(localStorage.getItem(storageKey))); } catch { unavailable(); }
  function save() {
    try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch { unavailable(); }
    header();
  }
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
    ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
  const icon = name => `<svg class="icon" aria-hidden="true"><use href="static/icons.svg#${name}"/></svg>`;
  const link = (to,label,cls="") => `<a class="${cls}" href="#${esc(to)}">${label}</a>`;
  const text = t => t ? `<p>${esc(t)}</p>` : "";
  const note = (heading,t) => t ? `<h2>${heading}</h2>${text(t)}` : "";
  const fold = (heading,t) => t ? `<details><summary>${heading}</summary>${text(t)}</details>` : "";
  const dateKey = d => [d.getFullYear(),d.getMonth()+1,d.getDate()].join("-");
  const done = r => Boolean(state.done[r.id]);
  const complete = () => rows.filter(done).sort((a,b)=>state.done[b.id]-state.done[a.id]);
  const levelOptions = value => levels.map(l=>`<option ${value===l?"selected":""}>${l}</option>`).join("");
  const shuffle = a => {
    const list = [...a];
    for (let i=list.length-1;i>0;i--) {
      const j=Math.floor(Math.random()*(i+1));
      [list[i],list[j]]=[list[j],list[i]];
    }
    return list;
  };
  // Keep the original course navigation, with browser-only alternatives.
  groups[0][1].splice(2,0,["course","In-depth lessons","book-open"]);
  groups[2][1].unshift(["cards","Flashcards","layers"]);
  groups[3][1] = groups[3][1].filter(([key])=>key!=="tutor");
  const names = Object.fromEntries(groups.flatMap(g=>g[1]));
  $("nav").innerHTML = groups.map(([name,items])=>`<h2>${name}</h2>`+
    items.map(([k,n,i])=>link(k,icon(i)+n)).join("")).join("");
  function header(){
    $("#xp").textContent = `${complete().length*10} XP`;
    $("#student").textContent = state.name || "Learner";
  }
  function cards(){
    return `<div class="cards">${skills.map(([key,name,i])=>{
      const set=lessons.filter(r=>r.skill===key), n=set.filter(done).length;
      const percent=Math.round(n*100/set.length);
      return link(key,`<div class="tile">${icon(i)}</div>${icon("chevron-right")}<h3>${name}</h3>
        <div class="between"><small>${n} / ${set.length} lessons</small><b>${percent}%</b></div>
        <progress aria-label="${name}" value="${percent}" max="100"></progress>`,`panel card ${key}`);
    }).join("")}</div>`;
  }
  function history(limit){
    const attempts = Object.entries(state.scores).sort((a,b)=>b[1].at-a[1].at).slice(0,limit);
    return `<section class="panel block progressList"><h3>Recent activity</h3>`+
      (attempts.map(([id,s])=>{
        const r=rows.find(r=>r.id===id);
        return r?`<div class="entry">${link("study/"+id,esc(r.title))}<small>${s.mark} ${done(r)?"✓":""}</small></div>`:"";
      }).join("") || `<p class="intro">Your results will appear here.</p>${link("course","Explore workshops →")}`)+"</section>";
  }
  function dashboard(){
    const path=lessons.filter(r=>r.level===state.level && r.kind==="Pathway");
    const next=path.find(r=>!done(r)) || lessons.find(r=>r.level===state.level&&!done(r)) || path[0];
    const dated=complete().map(r=>dateKey(new Date(state.done[r.id])));
    const today=dated.filter(d=>d===dateKey(new Date())).length*10;
    const week=Array.from({length:7},(_,i)=>{
      const d=new Date();d.setDate(d.getDate()-(d.getDay()+6)%7+i);
      const active=dated.includes(dateKey(d));
      return `<div class="${dateKey(d)===dateKey(new Date())?"today":""}">${"MTWTFSS"[i]}<span class="${active?"active":""}">${active?"✓":""}</span></div>`;
    }).join("");
    main.innerHTML=`<div class="between welcome"><div><h1>Welcome${dated.length?" back":""}, ${esc(state.name||"learner")}! 👋</h1>
      <p class="intro">${today>=state.goal?"Daily goal reached!":"Ready to practice your English today?"}</p></div>
      ${link("settings",icon("graduation-cap")+state.level+icon("chevron-down"),"level")}</div>
      <div class="focus-grid"><section class="hero"><div class="badge">${icon("book-open")} Up next · ${next.level} ${names[next.skill]}</div>
      <h2>${esc(next.title)}</h2><p>${esc(next.topic)}</p>
      <div class="meter"><progress value="${path.filter(done).length}" max="${path.length}"></progress>${path.filter(done).length} / ${path.length} path lessons</div>
      ${link("study/"+next.id,(dated.length?"Continue learning":"Start learning")+icon("arrow-right"),"primary")}</section>
      <section class="panel goal"><div class="between"><h3>Daily goal</h3>${link("settings",icon("pen-line")+'<span hidden>Edit goal</span>')}</div>
      <div class="ring" style="--filled:${Math.min(100,today/state.goal*100)}%"><div><b>${today} / ${state.goal}</b><small>XP today</small></div></div>
      <div class="week">${week}</div></section></div>
      <div class="section-heading"><h2>Skill progress</h2>${link("path","Learning path →")}</div>${cards()}
      <div class="section-heading"><h2>Learning overview</h2>${link("progress",`${lessons.filter(done).length} / ${lessons.length} lessons →`)}</div>
      <div class="focus-grid">${history(4)}<section class="panel block"><h3>In-depth lessons</h3><p class="intro">Study at your own pace with guided practice and mastery checks.</p>${link("course","Explore all "+rows.filter(r=>r.kind==="Workshop").length+" workshops →")}</section></div>`;
  }
  function filterBox(list,render,initial=""){
    main.insertAdjacentHTML("beforeend",`<div class="finder"><input type="search" aria-label="Search" placeholder="Search by topic or keyword">
      <select aria-label="CEFR level"><option value="">All levels</option>${levelOptions(initial)}</select></div>
      <small id="count" role="status"></small><div id="results"></div>`);
    const search=$(".finder input"),level=$(".finder select");
    function update(){
      const q=search.value.trim().toLowerCase();
      const filtered=list.filter(r=>(!level.value||(r.level||r.level_id)===level.value) &&
        [r.title,r.topic,r.objective,r.kind,r.term,r.definition,r.skill,r.part_of_speech,r.collocations,r.details?.prompt,
          r.details?.focus,r.details?.practice,...(r.deck?window.grammarCards[r.deck]:r.cards||[]).map(card=>card[0])].join(" ").toLowerCase().includes(q));
      $("#count").textContent=filtered.length+" results";
      $("#results").innerHTML=filtered.length?render(filtered):text("Try another search or choose All levels.");
    }
    level.onchange=search.oninput=update;
    update();
  }
  function catalog(page,section){
    const kinds={course:"Workshop",path:"Pathway",exams:"Exam",ielts:"IELTS",guides:"Guide"};
    const descriptions={course:"Study a topic, practise, then score 8 out of 10 to master it.",path:"Follow the original learning path from A1 to C2.",exams:"Self-marked practice · Results are for study only.",ielts:"Academic and General Training reading practice · No official band scores.",quests:"Complete an unfinished activity at your level for 10 XP.",practice:"Choose a skill activity or revisit a lesson.",library:"Browse lessons, guides and practice across all levels."};
    let list=rows.filter(r=>kinds[page]?r.kind===kinds[page]:page==="library"?true:page==="quests"?!done(r):page==="practice"?!r.lesson:r.skill===(page==="wordlessons"?"vocabulary":page));
    if(skills.some(([s])=>s===page))list.sort((a,b)=>Number(!!a.lesson)-Number(!!b.lesson));
    const bank={reading:"Reading",writing:"Writing",listening:"Listening",speaking:"Speaking"}[page];
    let switcher=page==="guides"?link("grammar","All grammar lessons"):page==="grammar"?link("guides","Grammar guides →"):"";
    if(page==="speaking"&&section!=="related"){
      if(section==="drills"||section==="talk")list=list.filter(r=>r.kind==="Speaking"&&r.details.repeat===(section==="drills"));
      switcher=link("speaking","All speaking")+link("speaking/drills","Pronunciation drills")+link("speaking/talk","Conversations");
    }
    descriptions.guides="Grammar reference, worked examples and flashcards · A1–C2";
    if(page==="ielts"){
      const track=section==="academic"?"Academic":section==="general"?"General Training":"";
      if(track)list=list.filter(r=>r.topic.startsWith(track));
      switcher=link("ielts","All workshops")+link("ielts/academic","Academic")+link("ielts/general","General Training");
    }
    if(bank){
      const activities=list.filter(r=>r.kind===bank),more=section==="related";
      list=more?list.filter(r=>r.kind!==bank):activities;
      const summary={reading:"reading exercises with answer explanations",writing:"writing assignments with model responses and self-review criteria",listening:"listening exercises with audio, transcripts and answer explanations",speaking:"speaking activities with three turns, models and coaching tips"};
      descriptions[page]=more?"Related lessons and other practice":`${list.length} ${summary[page]} · A1–C2`;
      switcher+=more?link(page,`All ${bank.toLowerCase()} activities`):link(page+"/related","Related lessons and practice →");
    }
    main.innerHTML=`<h1>${names[page]}</h1><p class="intro">${descriptions[page]||"Choose a lesson or practice activity."}</p>
      <div class="filters">${switcher}${link("cards","Grammar flashcards")}${link("path","Pathway")}${link("course","Workshops")}${link("practice","Practice")}${link("vocabulary","Word bank")}${link("exams","Exams")}</div>`;
    if(page==="grammar"){
      main.insertAdjacentHTML("beforeend",`<div class="topic-grid">${topics.map(([name,keys])=>
        `<section class="panel block"><h2>${esc(name)}</h2>${keys.map(key=>{
          const r=reviews.find(item=>item.key===key);
          return `<div class="entry">${link("study/"+r.id,(done(r)?"✓ ":"")+esc(r.title))}${link("cards/"+key,"Cards →")}</div>`;
        }).join("")}</section>`).join("")}</div><h2>All grammar lessons</h2>`);
    }
    filterBox(list,items=>`<div class="guide-grid">${items.map(r=>link("study/"+r.id,
      `<small>${r.level} · ${esc(r.kind)} · ${esc(r.skill)}</small><h3>${esc(r.title)}</h3><p>${esc(r.objective||r.topic||r.details?.focus?.slice(0,90)||(r.details?.target?`${r.details.target} words · ${r.details.lesson.split(". ")[0]}`:""))}</p>
      <strong>${done(r)?"✓ Review":state.scores[r.id]?"Try again":"Open"} →</strong>`,`panel guide-card ${r.skill}`)).join("")}</div>`,page==="quests"?state.level:"");
  }
  function dictionary(){
    main.innerHTML=`<h1>Vocabulary</h1><p class="intro">${words.length.toLocaleString("en")} entries · Open any word for examples or study it as a flashcard.</p><div class="filters">${link("wordlessons","Vocabulary lessons →")}${link("cards/vocabulary","Vocabulary flashcards →")}${link("cards","Grammar flashcards →")}<a href="static/word-credits.txt">Sources & licences</a></div>`;
    const byTerm=new Map(words.map(w=>[w.term,w]));
    filterBox(words,items=>`<div class="list">${items.map(w=>`<details class="panel reference word" data-word="${esc(w.term)}"><summary>${esc(w.term)}<small>${w.level_id} · ${esc(w.part_of_speech)}</small></summary></details>`).join("")}</div>`);
    $("#results").addEventListener("toggle",e=>{
      const el=e.target,w=byTerm.get(el.dataset.word);
      if(w&&el.open&&el.childElementCount===1)el.insertAdjacentHTML("beforeend",
        definition(w)+link("cards/vocabulary/"+encodeURIComponent(w.term),"Study this card →","textlink"));
    },true);
  }
  function definition(w){
    const field=(label,value)=>value?`<p><b>${label}:</b> ${esc(value)}</p>`:"";
    return text(`${w.level_id} · ${w.part_of_speech} · ${w.ipa} · ${w.pronunciation}`)+`<button class="textlink" data-say="${esc(w.term)}" data-lang="${w.us?'en-US':'en-GB'}">Listen ${icon("headphones")}</button>`+
      field("Meaning",w.definition)+text(w.example)+text(w.second_example)+field("Usage",w.usage)+
      field("Word combinations",w.collocations)+field("Related forms",w.related_forms)+
      field("Similar or related",w.synonyms)+field("Contrast",w.antonyms)+field("Watch out",w.mistake);
  }
  function flashcards(mode,term){
    const vocab=mode==="vocabulary";
    const groups=vocab?Object.fromEntries(levels.map(l=>[l,words.filter(w=>w.level_id===l)])):window.grammarCards;
    const all=Object.values(groups).flat();
    let deck=all,i=0;
    main.innerHTML=`<section class="deck"><h1>Flashcards</h1>
      <div class="filters"><a href="#cards" ${!vocab?'aria-current="page"':""}>Grammar</a>
      <a href="#cards/vocabulary" ${vocab?'aria-current="page"':""}>Vocabulary</a></div>
      <div class="finder"><select aria-label="Choose a deck"><option value="">All ${vocab?"levels":"topics"}</option>
      ${Object.keys(groups).map(g=>`<option>${esc(g)}</option>`).join("")}</select>
      ${vocab?`<select id="subset" aria-label="Study set"></select>`:""}
      <button id="mix">Shuffle</button><small id="position"></small></div>
      <div class="actions" id="card-lesson"></div>
      <progress aria-label="Card position"></progress>
      <article class="panel" aria-live="polite"><h2 id="question"></h2>
      <div id="meaning" hidden></div>
      <button class="primary" id="flip" aria-controls="meaning" aria-expanded="false">Show answer</button></article>
      <div class="between"><button id="prev">← Previous</button>
      <select id="jump" aria-label="Jump to a card"></select><button id="forward">Next →</button></div>
      ${vocab?'<a class="textlink" href="static/word-credits.txt">Sources & licences</a>':""}</section>`;
    const topic=$(".deck .finder select"), jump=$("#jump"), flip=$("#flip"), meaning=$("#meaning");
    function show(){
      window.speechSynthesis?.cancel();
      const card=deck[i];
      const review=!vocab&&cardSources.find(r=>groups[r.deck].includes(card));
      $("#card-lesson").innerHTML=review?link("study/"+review.id,`Lesson: ${esc(review.title)} →`):link("vocabulary","Word bank →");
      jump.value=i;
      $("#position").textContent=`${i+1} of ${deck.length}`;
      $(".deck progress").max=deck.length;
      $(".deck progress").value=i+1;
      $("#question").textContent=vocab?card.term:card[0];
      meaning.hidden=true;
      flip.textContent=vocab?"Reveal meaning":"Show answer";
      flip.setAttribute("aria-expanded","false");
      meaning.innerHTML=vocab?definition(card):`<p>${esc(card[1])}</p><blockquote>${esc(card[2]).replace(/\*([^*]+)\*/g,"<strong>$1</strong>")}</blockquote><p>${esc(card[3])}</p>`;
    }
    function start(list){
      deck=list;i=0;
      jump.innerHTML=deck.map((card,index)=>`<option value="${index}">${esc(vocab?card.term:card[0])}</option>`).join("");
      show();
    }
    flip.onclick=()=>{
      meaning.hidden=!meaning.hidden;
      flip.setAttribute("aria-expanded",String(!meaning.hidden));
      flip.textContent=meaning.hidden?(vocab?"Reveal meaning":"Show answer"):"Hide answer";
    };
    function chooseSet(){
      const pool=groups[topic.value]||words;
      const set=$("#subset");
      set.innerHTML=`<option value="">All ${pool.length} words</option>`+
        Array.from({length:Math.ceil(pool.length/50)},(_,j)=>{
          const from=j*50,end=Math.min(from+50,pool.length);
          return `<option value="${from}">${from+1}–${end} · ${esc(pool[from].term)} – ${esc(pool[end-1].term)}</option>`;
        }).join("");
      set.onchange=()=>start(set.value===""?pool:pool.slice(+set.value,+set.value+50));
      start(pool);
    }
    topic.onchange=()=>{
      if(vocab)return chooseSet();
      const review=cardSources.find(r=>r.deck===topic.value);
      location.hash=review?"cards/"+review.key:"cards";
    };
    $("#mix").onclick=()=>start(shuffle(deck));
    jump.onchange=()=>{i=Number(jump.value);show();};
    $("#prev").onclick=()=>{i=(i+deck.length-1)%deck.length;show();};
    $("#forward").onclick=()=>{i=(i+1)%deck.length;show();};
    const selected=cardSources.find(r=>r.key===mode);
    if(selected)topic.value=selected.deck;
    if(vocab){
      chooseSet();
      const index=words.findIndex(w=>encodeURIComponent(w.term)===term);
      if(index>=0){i=index;show();}
      else start(shuffle(words));
    }else start(groups[topic.value]||all);
  }
  function mark(row,score,passed){
    state.scores[row.id]={mark:score,at:Date.now()};
    const fresh=passed&&!done(row);
    if(fresh)state.done[row.id]=Date.now();
    save();
    return fresh?" · Completed! +10 XP":passed?" · Completed":"";
  }
  function quiz(row,ids,practice){
    const form=document.createElement("form");
    const qs=ids.map(id=>questions[id]);
    form.innerHTML=`<h2>${practice?"Guided practice":row.kind==="Workshop"?"Mastery checkpoint":"Check your answers"}</h2>`+
      (practice?"":text(`Score ${Math.ceil(qs.length*.8)} out of ${qs.length} to complete this activity.`))+
      qs.map((q,i)=>`<div>${q.passage&&q.passage!==row.example&&q.passage!==qs[i-1]?.passage?text(q.passage):""}
        <fieldset><legend>${i+1}. ${esc(q.prompt==="___"?"Choose the correctly written sentence.":q.prompt)}</legend>`+
        (q.choices.length?shuffle(q.choices).map(c=>`<label><input required type="radio" name="q${i}" value="${esc(c)}">${esc(c)}</label>`).join(""):
          `<input name="q${i}" required pattern=".*\\S.*" aria-label="Answer ${i+1}" autocomplete="off">`)+
        `</fieldset></div>`).join("")+`<button class="primary">Check answers</button>`;
    form.onsubmit=e=>{
      e.preventDefault();
      const data=new FormData(form);
      const normalize=t=>t.trim().toLowerCase().replace(/[’]/g,"'").replace(/\s+/g," ");
      let score=0;
      form.querySelectorAll("fieldset").forEach((field,i)=>{
        const q=qs[i], answer=data.get("q"+i);
        const ok=q.choices.length?q.keys.includes(answer):q.keys.some(k=>normalize(k)===normalize(answer));
        score+=Number(ok);
        field.disabled=true;
        field.insertAdjacentHTML("beforeend",`<div class="feedback"><b>${ok?"✓ Correct":"Answer: "+esc(q.keys[0])}</b><br>${esc(q.why)}</div>`);
      });
      const result=`${score} / ${qs.length}`;
      const award=practice?"":mark(row,result,score*5>=qs.length*4);
      form.querySelector("button").remove();
      form.insertAdjacentHTML("afterbegin",`<section class="notice" role="status">${result} correct${award}<button type="button" class="textlink">Try again</button></section>`);
      form.querySelector("button").onclick=()=>{form.remove();quiz(row,ids,practice);};
      form.querySelector(".notice").scrollIntoView();
    };
    $("article").insertBefore(form,$("#next"));
  }
  let releaseRecordings;
  function speakingPractice(d){
    const examples=d.examples.map(([line,tip])=>`<button class="textlink" data-say="${esc(line)}">${icon("headphones")}${esc(line)}</button>${text(tip)}`).join("");
    return text(d.focus)+text(d.practice)+
      `<details ${d.repeat?"open":""}><summary>Listen to ${d.repeat?"examples":"sample replies"}</summary>${examples}</details>
      <p><small>Optional: record up to 90 seconds per turn. Audio stays on this page and is deleted when you leave. Review your own delivery; device voices may stress words differently.</small></p>`+
      d.prompts.map((p,i)=>`<section class="voice-turn">
        ${note(`Turn ${i+1} · ${d.repeat?"Listen and repeat":"Speak aloud"}`,p.question)}
        <button class="textlink" data-say="${esc(d.repeat?p.model:p.question)}">${icon("headphones")} Listen to ${d.repeat?"model":"question"}</button>
        <div class="actions"><button class="primary record" type="button">Record turn ${i+1}</button>
        <button class="discard" type="button" hidden>Delete recording</button></div>
        <small role="status"></small><audio controls hidden aria-label="Your recording for turn ${i+1}"></audio>
        ${fold("Compare your answer",p.model+"\n"+p.tip)}</section>`).join("");
  }
  function enableRecording(){
    const turns=[...document.querySelectorAll(".voice-turn")];
    const controls=[...document.querySelectorAll("article [data-say],.record,.discard,#reviewed")];
    let suspended=[];
    const cleanup=[];
    let closed=false, busy=false;
    releaseRecordings=()=>{
      closed=true;
      cleanup.forEach(clear=>clear());
      releaseRecordings=null;
    };
    for(const turn of turns){
      const button=turn.querySelector(".record"),remove=turn.querySelector(".discard");
      const audio=turn.querySelector("audio"),status=turn.querySelector("[role=status]");
      const label=button.textContent;
      if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){
        button.disabled=true;
        status.textContent="Recording unavailable here. Speak aloud and compare with the model.";
        continue;
      }
      let stream,recorder,url,timer;
      function discard(){
        if(!url)return;
        audio.pause();
        audio.removeAttribute("src");
        audio.load();
        URL.revokeObjectURL(url);
        url=null;
        audio.hidden=remove.hidden=true;
      }
      function stop(){
        clearTimeout(timer);
        if(recorder?.state==="recording")recorder.stop();
        stream?.getTracks().forEach(track=>track.stop());
        stream=null;
      }
      function finish(message){
        stop();
        recorder=null;
        busy=false;
        suspended.forEach(control=>control.disabled=false);
        suspended=[];
        status.textContent=message;
        button.textContent=label;
      }
      cleanup.push(()=>{stop();discard();});
      remove.onclick=()=>{discard();status.textContent="Recording deleted.";};
      audio.onplay=()=>{
        if(busy){audio.pause();return;}
        window.speechSynthesis?.cancel();
        turns.forEach(t=>{const a=t.querySelector("audio");if(a!==audio)a.pause();});
      };
      button.onclick=async()=>{
        if(recorder){button.disabled=true;stop();return;}
        if(busy||closed)return;
        busy=true;
        suspended=controls.filter(control=>!control.disabled);
        suspended.forEach(control=>control.disabled=true);
        window.speechSynthesis?.cancel();
        turns.forEach(t=>t.querySelector("audio").pause());
        status.textContent="Waiting for microphone access…";
        try{
          stream=await navigator.mediaDevices.getUserMedia({audio:true});
          if(closed){stop();return;}
          const take=new MediaRecorder(stream),chunks=[];
          recorder=take;
          take.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
          take.onerror=()=>{if(!closed&&recorder===take)finish("Recording interrupted. Try again.");};
          take.onstop=()=>{
            if(closed||recorder!==take)return;
            if(!chunks.length){finish("No recording received. Try again.");return;}
            discard();
            url=URL.createObjectURL(new Blob(chunks,{type:take.mimeType||chunks[0].type}));
            audio.src=url;
            audio.hidden=remove.hidden=false;
            finish("Replay your answer, then compare it with the model.");
          };
          take.start();
          button.disabled=false;
          button.textContent="Stop recording";
          status.textContent="Recording… Stops automatically after 90 seconds.";
          timer=setTimeout(stop,90000);
        }catch{
          if(!closed)finish("Microphone unavailable. Check permissions or practise aloud without recording.");
        }
      };
    }
  }
  function productive(row){
    const d=row.details;
    $("article").insertAdjacentHTML("beforeend",(row.kind==="Writing"?
      (d.prompt.includes(d.lesson)?"":text(d.lesson))+note("Your task",d.prompt)+text(d.target?`Word target: ${d.target}`:"")+note("Useful vocabulary",d.vocabulary)+note("Grammar",d.grammar)+fold("Writing frame",d.template)+
      `<label for="draft">Your draft</label><textarea id="draft" rows="9" placeholder="Write here…"></textarea><small id="wordCount"></small>`+
      fold("Sample response",d.sample)+fold("Review your draft",[d.analysis,d.revision,...d.rubric].filter(Boolean).join("\n\n")):
      speakingPractice(d))+
      `<button id="reviewed" class="primary">Mark self-review complete</button>`);
    if(row.kind==="Speaking")enableRecording();
    if($("#draft")){
      const draft=$("#draft");
      draft.value=state.drafts[row.id]||"";
      const count=()=>$("#wordCount").textContent=`${draft.value.match(/\S+/g)?.length||0} words · Browser draft`;
      draft.oninput=()=>{state.drafts[row.id]=draft.value;save();count();};
      count();
    }
    $("#reviewed").onclick=e=>{
      e.target.textContent="Self-reviewed"+mark(row,"Self-review",true);
      e.target.disabled=true;
    };
  }
  function study(row,testing){
    const back={Pathway:"path",Workshop:"course",Exam:"exams",IELTS:"ielts",Guide:"guides"}[row.kind]||row.skill;
    const practice=row.practice?.length&&!testing;
    main.innerHTML=`<article class="panel article guide-body">${link(back,"← "+names[back])}
      <small>${row.level} · ${esc(row.topic||row.kind)}</small><h1>${esc(row.title)}</h1></article>`;
    if(row.details)return productive(row);
    if(row.cards&&!testing){
      $("article").insertAdjacentHTML("beforeend",`<div class="actions">${link("cards/"+row.id,"Practise this guide’s flashcards →","primary")}</div>`);
    }
    if(row.deck){
      $("article").insertAdjacentHTML("beforeend",`<div class="actions">${link("cards/"+row.key,`Study ${window.grammarCards[row.deck].length} flashcards →`,"primary")}</div>`);
    }
    const audio=row.audio?`<audio controls preload="metadata" src="${esc(row.audio)}"></audio>
      <label>Playback speed <select id="speed"><option>0.75</option><option selected>1</option><option>1.25</option><option>1.5</option></select></label>`:"";
    $("article").insertAdjacentHTML("beforeend",testing&&row.practice?.length?
      link("study/"+row.id,"Review the lesson")+text(row.reference):
      text(row.objective)+text(row.concept)+note("How it works",row.rule)+audio+
      (audio?fold("Transcript",row.example):row.example?`<blockquote>${esc(row.example)}</blockquote>`:"")+
      (row.skill==="listening"&&!audio&&row.example?`<button class="textlink" data-say="${esc(row.example)}">Listen to example</button>`:"")+
      text(row.gloss)+(row.id.startsWith("lesson-plus-reading-archive-")?
        '<a href="static/reading-credits.txt" target="_blank" rel="noopener">Sources and CC BY-SA 4.0 licence</a>':"")+
      note("Watch out",row.error)+note("Try it yourself",row.task)+text(row.independent)+
      note("Apply it in a new situation",row.transfer)+fold("Worked solution",row.solution)+note("Remember",row.summary));
    if(audio)$("#speed").onchange=e=>{$("audio").playbackRate=Number(e.target.value);};
    if(row.deck){
      const related=[...row.guides.map(key=>"lesson-grammar-"+key),...(row.related||[])];
      const glossary=window.grammarCards[row.deck].map(([term,meaning,example,explanation])=>
        `<details><summary>${esc(term)}</summary>${text(meaning)}<blockquote>${esc(example).replace(/\*([^*]+)\*/g,"<strong>$1</strong>")}</blockquote>${text(explanation)}</details>`).join("");
      $("article").insertAdjacentHTML("beforeend",`<h2>Terms and meanings</h2>${glossary}
        ${related.length?`<h2>Related lessons</h2><div class="filters">${related.map(id=>link("study/"+id,esc(rows.find(r=>r.id===id).title))).join("")}</div>`:""}`);
    }
    quiz(row,practice?row.practice:row.test,practice);
    const list=row.deck?topics.flatMap(([,keys])=>keys.map(key=>reviews.find(r=>r.key===key))):rows.filter(r=>r.kind===row.kind&&r.level===row.level),next=list[list.indexOf(row)+1];
    $("article").insertAdjacentHTML("beforeend",`<div class="actions" id="next">${practice?link("study/"+row.id+"/test","Take assessment →","primary"):next?link("study/"+next.id,"Next: "+esc(next.title)+" →"):link(back,"Back to "+names[back])}</div>`);
  }
  function settings(){
    main.innerHTML=`<form class="panel article account"><h1>Settings</h1>${text("Your name, scores and drafts are stored in this browser. Clearing site data removes them.")}
      <label>Display name<input maxlength="30" value="${esc(state.name)}"></label>
      <label>Learning level <select>${levelOptions(state.level)}</select></label>
      <label>Daily XP goal<input type="number" min="10" max="1000" step="10" value="${state.goal}" required></label>
      <button class="primary">Save changes</button></form>`;
    $("form").onsubmit=e=>{
      e.preventDefault();
      state.name=$("main input").value.trim();
      state.level=$("main select").value;
      state.goal=Number($("input[type=number]").value);
      save();location.hash="dashboard";
    };
  }
  names.wordlessons="Vocabulary lessons";
  names.cards="Flashcards";
  names.guides="Grammar guides";
  function render(){
    releaseRecordings?.();
    navigation(false);profile.open=false;
    window.speechSynthesis?.cancel();
    const [page,id,section]=location.hash.slice(1).split("/");
    const row=page==="study"&&rows.find(r=>r.id===id);
    const active=row?({Pathway:"path",Workshop:"course",Exam:"exams",IELTS:"ielts"}[row.kind]||row.skill):Object.hasOwn(names,page)?page:"dashboard";
    $("header b").textContent=names[active];
    document.title=(row?.title||names[active])+" · English Mastery";
    document.querySelectorAll("nav a").forEach(a=>{
      if(a.hash==="#"+active)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
    });
    header();
    if(row)study(row,section==="test");
    else if(active==="dashboard")dashboard();
    else if(active==="settings")settings();
    else if(active==="progress")main.innerHTML=`<h1>Progress</h1><p class="intro">${lessons.filter(done).length} of ${lessons.length} lessons mastered · ${complete().length} activities completed</p>${cards()}<br>${history(rows.length)}`;
    else if(active==="vocabulary"||active==="words")dictionary();
    else if(active==="cards")flashcards(id,section);
    else catalog(active,id);
    window.scrollTo(0,0);
    main.focus({preventScroll:true});
  }
  main.addEventListener("click",e=>{
    const button=e.target.closest("[data-say]");
    if(!button)return;
    if(!window.speechSynthesis){
      if(!button.nextElementSibling?.classList.contains("voice-warning")){
        button.insertAdjacentHTML("afterend",'<small role="status" class="voice-warning">Speech unavailable on this device. Use the written example.</small>');
      }
      return;
    }
    document.querySelectorAll(".voice-turn audio").forEach(audio=>audio.pause());
    speechSynthesis.cancel();
    const voice=new SpeechSynthesisUtterance(button.dataset.say);
    voice.lang=button.dataset.lang||"en-GB";
    speechSynthesis.speak(voice);
  });
  $("nav").addEventListener("click",()=>navigation(false));
  window.addEventListener("hashchange",render);
  window.addEventListener("pagehide",()=>releaseRecordings?.());
  window.addEventListener("pageshow",event=>{if(event.persisted)render();});
  render();
})();
