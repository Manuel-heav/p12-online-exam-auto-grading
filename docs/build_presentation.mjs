import fs from 'node:fs/promises';
import path from 'node:path';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const OUT = path.resolve('docs/.presentation-draft');
await fs.mkdir(OUT,{recursive:true});
const ppt = Presentation.create({slideSize:{width:1280,height:720}});
const C={navy:'#17213E',blue:'#3D59DB',pale:'#EDF1FF',white:'#FFFFFF',gray:'#62708A',line:'#DCE3F1',green:'#189D79',soft:'#F7F9FD'};

function rect(slide,x,y,w,h,fill,r=0){return slide.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:'none',width:0},borderRadius:r});}
function txt(slide,value,x,y,w,h,size=20,color=C.navy,bold=false,align='left'){
  const s=slide.shapes.add({name:'Text '+value.slice(0,28),geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  s.text=value;s.text.style={fontSize:`${size}pt`,typeface:'Arial',color,bold,alignment:align,verticalAlignment:'middle',insets:0,autoFit:'shrinkText'};return s;
}
function base(title,subtitle,index){const s=ppt.slides.add();s.background.fill=C.white;rect(s,0,0,12,720,C.blue);txt(s,title,70,54,1130,64,32,C.navy,true).name='Title';txt(s,subtitle.replace(/\.$/,''),70,127,1120,40,17,C.gray).name='Subtitle';rect(s,70,666,1135,1,C.line);txt(s,'P12 ONLINE EXAM AND AUTO-GRADING',70,678,750,20,9,C.gray,true);txt(s,String(index),1160,675,45,24,10,C.gray,false,'right');return s;}
function label(s,value,x,y,w=200){txt(s,value.toUpperCase(),x,y,w,26,11,C.blue,true)}
function block(s,x,y,w,h,title,body,accent=C.blue){rect(s,x,y,w,h,C.soft,12);rect(s,x,y,6,h,accent,3);txt(s,title,x+23,y+17,w-45,34,20,C.navy,true);txt(s,body,x+23,y+57,w-45,h-68,14,C.gray)}
function notes(s,cue,sources='Source: supplied SWEG5107 assignment PDF, pages 1-3 and 11-13; project repository.'){
  s.speakerNotes.text=`Presenter cue: ${cue}\n${sources}`;
}

// 1 Cover with editable exam sheet illustration.
{
 const s=ppt.slides.add();s.background.fill=C.navy;
 rect(s,0,0,13,720,C.blue);txt(s,'SOFTWARE COMPONENT DESIGN  /  SWEG5107',66,58,850,33,13,'#AEBFFF',true);
 txt(s,'Online Exam and\nAuto-Grading System',66,177,790,196,44,C.white,true);
 txt(s,'A six-component classroom project',66,405,750,47,21,'#C9D2EF');
 txt(s,'P12  ·  Five-member team  ·  22 December 2026',66,600,800,42,15,'#AEBFFF');
 rect(s,930,153,250,334,C.white,16);rect(s,960,198,177,15,C.pale,4);rect(s,960,239,157,10,'#CFD8EE',4);rect(s,960,272,175,10,'#CFD8EE',4);
 for(let i=0;i<3;i++){rect(s,960,324+i*40,18,18,C.pale,9);rect(s,992,329+i*40,124,8,'#CFD8EE',4)}
 rect(s,1060,432,84,35,C.green,17);txt(s,'✓',1084,435,40,27,18,C.white,true);
 notes(s,'Introduce the course brief, the four required P12 features, and the five named team members.');
}
// 2 scope
{
 const s=base('One workflow covers the four required features','Instructors publish exams, students submit answers and the system reports scores',2);
 const steps=[['01','Question bank','Instructor writes reusable objective questions.'],['02','Timed exam','A schedule and server deadline control access.'],['03','Automatic grade','The grading service checks saved answers.'],['04','Results','Notifications and reports show the outcome.']];
 steps.forEach((a,i)=>{const x=70+i*286;rect(s,x,238,265,290,C.soft,13);txt(s,a[0],x+20,260,70,47,27,C.blue,true);txt(s,a[1],x+20,326,220,34,20,C.navy,true);txt(s,a[2],x+20,381,219,96,16,C.gray)});
 notes(s,'Member 1: explain the two roles and four feature scope. State that payments are optional for P12 and excluded.');
}
// 3 architecture
{
 const s=base('Six independently packaged services','Each service exposes a defined HTTP contract and owns its data.',3);
 const items=[['Authentication','IAuth','Users and roles'],['Question Bank','IQuestions','Question keys'],['Exam Attempts','IExams','Timer and autosave'],['Auto-Grading','IGrade','Objective scoring'],['Notifications','INotify','In-app events'],['Reports','IReports','Analysis and PDF']];
 items.forEach((a,i)=>{let x=70+(i%3)*382,y=223+Math.floor(i/3)*190;rect(s,x,y,352,154,i===2?C.pale:C.soft,12);rect(s,x,y,6,154,i===2?C.green:C.blue,3);txt(s,a[0],x+23,y+16,310,31,20,C.navy,true);txt(s,a[1],x+23,y+56,290,23,14,C.blue,true);txt(s,a[2],x+23,y+96,290,30,15,C.gray)});
 notes(s,'Members 1 and 2: refer to the detailed UML ball-and-socket diagram in the repository. Explain provided versus required interfaces, separate SQLite volumes, and Nginx as the browser entry point.','Source: project component diagram and six OpenAPI JSON contracts.');
}
// 4 interface contract
{
 const s=base('The grading contract keeps answer keys on the server','Students send choices to Exam. Only internal services can retrieve the answer key',4);
 block(s,70,226,348,275,'Exam submits','POST /internal/grade\nquestion_ids: [integer]\nanswers: {question_id: option_index}');
 block(s,466,226,348,275,'Grading fetches','POST /internal/questions\nBank returns correct_index for each question.',C.green);
 block(s,862,226,348,275,'Grading returns','score, total, percent and per-question details.');
 txt(s,'OpenAPI JSON files document every service route and data model.',70,552,1080,40,17,C.navy,true);
 notes(s,'Member 2: show a checked-in OpenAPI file. Explain that the browser never sees correct_index before submission.','Source: contracts/grading.openapi.json, contracts/bank.openapi.json, services/grading.py.');
}
// 5 instructor demo
{
 const s=base('How instructors publish an exam','Use synthetic content and a start time that is open during the presentation.',5);
 block(s,70,236,350,271,'1. Sign in','Use the instructor demo account. Role checks block student authoring.');
 block(s,465,236,350,271,'2. Add a question','Write a prompt, four choices, a topic and the correct option.');
 block(s,860,236,350,271,'3. Publish','Choose questions, start/end times, duration and pass mark.');
 notes(s,'Member 2: run the live instructor demo. Edit a question before publishing. Once published, its answer key stays fixed. Archiving keeps existing attempts intact.');
}
// 6 student demo
{
 const s=base('How students save and resume an exam','Answers save after each choice and the attempt can be resumed.',6);
 rect(s,70,226,1140,291,C.soft,14);txt(s,'START',105,259,155,36,16,C.blue,true);txt(s,'AUTOSAVE',452,259,220,36,16,C.blue,true);txt(s,'SUBMIT',946,259,190,36,16,C.blue,true);
 rect(s,175,340,900,8,C.line,4);for(const x of [187,555,1052])rect(s,x,329,30,30,C.blue,15);
 txt(s,'Server stores started_at and deadline_at.',105,392,310,70,17,C.navy);txt(s,'Browser sends chosen options to Exam.',440,392,310,70,17,C.navy);txt(s,'A final grade locks the attempt.',840,392,290,70,17,C.navy);
 notes(s,'Member 3: register a synthetic student, start the exam, select an answer, refresh and resume it. Mention that the visible countdown is derived from the server deadline.','Source: services/exam.py; web/app.js.');
}
// 7 grade and notification
{
 const s=base('How submission triggers grading and a result message','Exam mediates the calls to Grading, Reports and Notifications.',7);
 const names=['Exam','Grading','Question Bank','Reports','Notifications'];
 names.forEach((n,i)=>{const x=70+i*232;rect(s,x,257,212,120,i===0?C.pale:C.soft,12);txt(s,n,x+13,282,185,38,18,C.navy,true,'center');txt(s,i<3?'Score path':'Result path',x+13,328,185,28,12,C.gray,false,'center')});
 txt(s,'One correct response out of one gives 100% in the live smoke test.',70,444,1100,58,20,C.navy,true);
 notes(s,'Member 4: submit the attempt and show the in-app notification. Explain that the answer key is fetched internally. The 100% figure is from the local one-question synthetic smoke test only.','Source: services/exam.py, services/grading.py, services/notifications.py; local smoke test.');
}
// 8 reports
{
 const s=base('Reports show scores, pass rate and question difficulty','Live report data stays separate from the synthetic Python tool output.',8);
 block(s,70,229,350,270,'Live instructor report','Filtered results, average score, pass rate and per-question success rate.');
 block(s,465,229,350,270,'PDF export','A role-scoped downloadable result report from the Reports service.',C.green);
 block(s,860,229,350,270,'Synthetic analysis','100 generated attempts. Mean score 68.4%; pass rate 89.0%.',C.blue);
 txt(s,'Synthetic figures demonstrate the analysis pipeline. They are not real student results.',70,539,1120,49,16,C.gray);
 notes(s,'Amanuael: show the live report and PDF. Then open the executed pandas/NumPy notebook at https://colab.research.google.com/drive/1U27leDA53GC-xKcIcUxf5Wc0vemUztga and point to the synthetic CSV, Excel and score-band outputs.','Source: services/reports.py; artifacts/score_distribution.csv; analysis/analyze.py.');
}
// 9 evidence
{
 const s=base('How we tested the six services','All 26 Python tests and the JavaScript regression test passed',9);
 block(s,70,236,350,250,'27 automated checks','Tests cover access rules, saved answers, published questions and matching PDF exports.');
 block(s,465,236,350,250,'7 containers','In Chrome, a student resumed a saved answer and scored 1 out of 1. The instructor exported the result.',C.green);
 block(s,860,236,350,250,'2 course tools','GitHub records the five pull requests and automated checks. Colab analyzes 100 synthetic attempts.');
 notes(s,'Show the Python and Node test output and the seven running containers. Open the linked GitHub Actions run in the contribution record.','Sources include tests/, docker-compose.yml, .github/workflows/ci.yml and the 22 December Chrome walkthrough.');
}
// 10 handoff
{
 const s=base('Five contributors and their components','Each pull request links a member’s implementation to the tests and demo',10);
 const rows=[['7','Bemnet · Authentication and roles'],['9','Amanuel Melkamu · Question bank'],['8','Alazar Zemene · Exams and autosave'],['10','Alan Sultan · Grading and notifications'],['6','Amanuael Kebede · Reports and analysis']];
 rows.forEach((r,i)=>{const y=210+i*77;rect(s,70,y,1138,61,i%2?C.white:C.soft,8);txt(s,'PR #'+r[0],85,y+12,100,36,14,C.blue,true,'center');txt(s,r[1],202,y+12,958,36,19,C.navy,true)});
 notes(s,'Each presenter explains one change and its test. The contribution record links the five pull requests. The README links the executed Colab notebook. OpenAI Codex assisted with implementation, testing and presentation preparation.','Source: supplied assignment PDF page 13; docs/contributions.md.');
}

const candidate=path.join(OUT,'candidate.pptx');
await (await PresentationFile.exportPptx(ppt)).save(candidate);
for(let i=0;i<ppt.slides.items.length;i++){
 const png=await ppt.export({slide:ppt.slides.items[i],format:'png',scale:.65});
 await fs.writeFile(path.join(OUT,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
console.log(candidate, ppt.slides.items.length);
