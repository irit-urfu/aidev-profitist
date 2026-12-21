const app = document.querySelector('#app');
const cities = ['Москва','Санкт-Петербург','Новосибирск','Екатеринбург','Казань','Нижний Новгород','Челябинск','Красноярск','Самара','Уфа'];
const months = ['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'];
const money = value => new Intl.NumberFormat('ru-RU').format(value) + ' ₽';
const today = () => {const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;};
let session = null;
let draft = null;
let operation = 0;
let controller = null;
try {
  const saved = JSON.parse(sessionStorage.getItem('kuda-session'));
  if (validSession(saved)) session=saved;
  else sessionStorage.removeItem('kuda-session');
} catch {sessionStorage.removeItem('kuda-session');}
if (history.state?.fromResults) history.replaceState({},'',location.href);

function validSession(value) {
  if(!value || typeof value!=='object' || !value.query || !Array.isArray(value.results) || !['price','weather','duration'].includes(value.sort))return false;
  const q=value.query;
  if(!cities.includes(q.city)||!['departure','return_date','today'].every(key=>typeof q[key]==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(q[key]))||!Number.isInteger(q.travelers)||q.travelers<1||q.travelers>10||!Number.isInteger(q.budget_rub)||q.budget_rub<1)return false;
  return value.results.every(result=>result && result.card && result.price && result.climate && result.flight &&
    ['id','city','country','photo','visa','holiday_type'].every(key=>typeof result.card[key]==='string') &&
    ['days','flights_rub','living_rub','total_rub'].every(key=>Number.isInteger(result.price[key])&&result.price[key]>=0) &&
    Number.isFinite(result.climate.temperature_c) && Number.isFinite(result.climate.precipitation_mm) &&
    Number.isInteger(result.flight.duration_minutes) && typeof result.flight.direct==='boolean');
}

function node(tag, text, attrs={}) {
  const element=document.createElement(tag);
  if(text!==null && text!==undefined) element.textContent=text;
  for(const [key,value] of Object.entries(attrs)) element.setAttribute(key,String(value));
  return element;
}
function action(text, href, callback) {
  const link=node('a',text,{href,class:'action'});
  link.addEventListener('click',event=>{if(event.ctrlKey||event.metaKey||event.shiftKey||event.button!==0)return;event.preventDefault();callback();});
  return link;
}
function navigate(path,state={}) {history.pushState(state,'',path);render();}
function start() {operation++;controller?.abort();controller=new AbortController();app.replaceChildren();return operation;}
function title(kicker,heading,description) {
  const block=node('div',null,{class:'heading'});
  block.append(node('p',kicker,{class:'eyebrow'}),node('h1',heading));
  if(description) block.append(node('p',description,{class:'muted'}));
  return block;
}
function save() {try{sessionStorage.setItem('kuda-session',JSON.stringify(session));}catch{/* A full browser store does not block the current search. */}}
async function request(path,body) {
  const response=await fetch(path,body===undefined?{signal:controller.signal}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:controller.signal});
  const data=await response.json();
  if(!response.ok){const error=new Error(data.error||'Не удалось выполнить запрос');error.errors=data.errors;error.status=response.status;throw error;}
  return data;
}
function loading(text) {const panel=node('section',null,{class:'state',role:'status','aria-live':'polite','aria-busy':'true'});panel.append(node('span',null,{class:'spinner','aria-hidden':'true'}),node('h1',text));app.append(panel);}
function failure(text,retry) {
  const panel=node('section',null,{class:'state',role:'alert'});panel.append(node('p','Не всё получилось',{class:'eyebrow'}),node('h1',text),node('p','Параметры сохранены. Попробуйте ещё раз.',{class:'muted'}));
  const button=node('button','Повторить');button.addEventListener('click',retry);panel.append(button,action('К подбору','/',()=>navigate('/')));app.append(panel);
}
function field(form,key,label,type,value,options,errors) {
  const wrap=node('div',null,{class:'field'});const id=`field-${key}`;wrap.append(node('label',label,{for:id}));
  const input=node(options?'select':'input',null,{id,name:key});
  if(options) for(const [value,text] of options)input.append(node('option',text,{value}));
  else input.type=type;
  input.value=value??'';
  if(key==='travelers'){input.min='1';input.max='10';input.step='1';}
  if(key==='budget_rub'){input.min='1';input.step='1';input.inputMode='numeric';}
  if(key==='departure')input.min=today();
  if(errors[key]){input.setAttribute('aria-invalid','true');input.setAttribute('aria-describedby',`${id}-error`);}
  wrap.append(input);
  if(errors[key]) wrap.append(node('p',errors[key],{id:`${id}-error`,class:'error'}));
  form.append(wrap);
}
function validate(query) {
  const errors={};
  for(const key of ['city','departure','return_date','travelers','budget_rub']) if(query[key]==='')errors[key]='Заполните поле';
  if(query.city && !cities.includes(query.city))errors.city='Выберите город из списка';
  if(query.departure && query.departure<query.today)errors.departure='Дата вылета не может быть раньше сегодняшней';
  if(query.return_date && query.departure && query.return_date<=query.departure)errors.return_date='Дата возвращения должна быть позже даты вылета';
  if(query.travelers!==''&&(!Number.isInteger(query.travelers)||query.travelers<1||query.travelers>10))errors.travelers='Укажите целое число от 1 до 10';
  if(query.budget_rub!==''&&(!Number.isInteger(query.budget_rub)||query.budget_rub<1))errors.budget_rub='Укажите целую сумму больше нуля';
  return errors;
}
function renderForm(errors={}) {
  start();const values=draft||session?.query||{};
  const layout=node('div',null,{class:'form-layout'});
  const intro=title('ПЛАНИРУЕМ ОТПУСК','Куда отправимся?','Даты и бюджет уже есть. Осталось найти место, куда хочется вернуться.');
  intro.append(node('p','Подберите направление по датам, бюджету и типу отдыха',{class:'intro-copy'}));
  const photo=node('img',null,{src:'/assets/antalya.jpg',alt:'Побережье Антальи',width:640,height:400,class:'intro-photo'});intro.append(photo,node('p','Один бюджет. Много возможных путешествий.',{class:'caption'}));
  const form=node('form',null,{novalidate:'',class:'panel search-form'});
  form.append(node('h2','Параметры поездки'));
  if(Object.keys(errors).length){const summary=node('div','Проверьте отмеченные поля',{role:'alert',tabindex:'-1',class:'error-summary'});form.append(summary);}
  const grid=node('div',null,{class:'form-grid'});
  field(grid,'city','Город вылета','text',values.city,[['','Выберите город'],...cities.map(c=>[c,c])],errors);
  field(grid,'travelers','Путешественники','number',values.travelers,null,errors);
  field(grid,'departure','Дата вылета','date',values.departure,null,errors);
  field(grid,'return_date','Дата возвращения','date',values.return_date,null,errors);
  field(grid,'budget_rub','Бюджет на всех, ₽','number',values.budget_rub,null,errors);
  field(grid,'holiday_type','Тип отдыха','text',values.holiday_type||'любой',[['любой','Любой'],['море','Море'],['горы','Горы'],['город','Город'],['природа','Природа']],errors);
  form.append(grid);
  const visa=node('label',null,{class:'check'});const checkbox=node('input',null,{type:'checkbox',name:'visa_free'});checkbox.checked=!!values.visa_free;visa.append(checkbox,node('span','Только без визы'));form.append(visa,node('button','Подобрать направления',{type:'submit'}),node('p','Стоимость — оценка на всех путешественников',{class:'hint'}));
  form.addEventListener('submit',event=>{
    event.preventDefault();const values=Object.fromEntries(new FormData(form));
    const query={...values,travelers:values.travelers===''?'':Number(values.travelers),budget_rub:values.budget_rub===''?'':Number(values.budget_rub),visa_free:checkbox.checked,today:today(),sort:'price'};
    draft=query;const errors=validate(query);
    if(Object.keys(errors).length){renderForm(errors);app.querySelector('.error-summary')?.focus();return;}
    runSearch(query,true);
  });
  layout.append(intro,form);app.append(layout);
}
async function runSearch(query,newSearch=false) {
  const revision=start();loading('Подбираем…');
  try {
    const data=await request('/api/search',query);if(revision!==operation)return;
    session=data;save();draft=null;
    if(newSearch)history.pushState({},'', '/results');
    renderResults();
  }catch(error){if(revision!==operation||error.name==='AbortError')return;app.replaceChildren();if(error.errors){renderForm(error.errors);}else{if(newSearch)history.pushState({},'','/results');failure('Не удалось загрузить результаты',()=>runSearch(query,false));}}
}
function renderResults() {
  if(!session){renderForm();return;}
  start();const query=session.query;
  app.append(title('ВАШИ ВАРИАНТЫ','Результаты подбора',`${query.city} · ${query.departure} — ${query.return_date} · ${query.travelers} чел. · до ${money(query.budget_rub)}`));
  app.append(action('Изменить','/',()=>{draft={...query};navigate('/');}));
  if(!session.results.length){const empty=node('section',null,{class:'state'});empty.append(node('h2','Ничего не нашлось — попробуйте увеличить бюджет или выбрать тип отдыха „любой“'),action('Изменить параметры','/',()=>{draft={...query};navigate('/');}));app.append(empty);return;}
  const bar=node('div',null,{class:'results-bar'});bar.append(node('p',`Найдено направлений: ${session.results.length}`));const label=node('label','Сортировка',{class:'sort-label'});const select=node('select',null,{'aria-label':'Сортировка'});
  for(const [value,text] of [['price','По стоимости'],['weather','По погоде'],['duration','По времени в пути']])select.append(node('option',text,{value}));select.value=session.sort;
  select.addEventListener('change',()=>runSearch({...session.query,sort:select.value}));label.append(select);bar.append(label);app.append(bar);
  const list=node('div',null,{class:'results-grid'});
  for(const result of session.results){
    const {card,price,climate,flight}=result;const item=node('article',null,{class:'result panel','data-result-id':card.id});
    const image=node('img',null,{src:card.photo,alt:card.city,width:640,height:400,loading:'lazy'});item.append(image);
    const content=node('div',null,{class:'result-content'});content.append(node('p',card.country,{class:'eyebrow'}),node('h2',card.city),node('p',money(price.total_rub),{class:'price'}),node('p','Оценка на всех путешественников',{class:'hint'}));
    const facts=node('div',null,{class:'facts'});const minutes=flight.duration_minutes;const duration=[minutes>=60?`${Math.floor(minutes/60)} ч`:'',minutes%60?`${minutes%60} мин`:''].filter(Boolean).join(' ');
    facts.append(node('span',`${climate.temperature_c} °C`),node('span',duration),node('span',flight.direct?'Прямой рейс':'С пересадкой'),node('span',`Виза ${card.visa}`));content.append(facts,action('Подробнее',`/destinations/${card.id}`,()=>navigate(`/destinations/${card.id}`,{fromResults:true})));item.append(content);list.append(item);
  }app.append(list);
}
function copyDestinationLink(id) {
  const url=new URL(`/destinations/${encodeURIComponent(id)}`,location.origin).href;
  const control=node('div');
  const button=node('button','Копировать ссылку',{type:'button'});
  const status=node('p','',{role:'status',class:'hint'});
  const link=node('input',null,{type:'text','aria-label':'Ссылка на направление',readonly:'',hidden:''});
  link.value=url;
  let copying=false;
  button.addEventListener('click',async()=>{
    if(copying)return;
    copying=true;
    try {
      await navigator.clipboard.writeText(url);
      link.hidden=true;
      status.textContent='Ссылка скопирована';
    } catch {
      link.hidden=false;
      status.textContent='Скопируйте ссылку вручную';
    } finally {
      copying=false;
    }
  });
  control.append(button,status,link);
  return control;
}
async function renderCard(id,chosenMonth) {
  const fromResults=history.state?.fromResults===true && session?.results.some(result=>result.card.id===id);
  const month=chosenMonth||(fromResults?Number(session.query.departure.slice(5,7)):new Date().getMonth()+1);
  const revision=start();loading('Загружаем направление…');
  try {
    const data=await request(`/api/destinations/${encodeURIComponent(id)}`,{month,...(fromResults?{query:session.query}:{})});
    if(revision!==operation)return;app.replaceChildren();
    app.append(action(fromResults?'К результатам':'К подбору',fromResults?'/results':'/',()=>navigate(fromResults?'/results':'/')));
    const {card,climate,price}=data;
    app.append(title(card.holiday_type,`${card.city}, ${card.country}`));
    if(card.available)app.append(copyDestinationLink(card.id));
    else app.append(node('p','Направление больше недоступно',{class:'notice',role:'status'}));
    const layout=node('div',null,{class:'card-layout'});const description=node('section',null,{class:'destination-copy'});
    description.append(node('img',null,{src:card.photo,alt:card.city,width:800,height:500,class:'destination-photo'}),node('p',card.description),node('p',`${money(card.daily_rub)} в день на человека`),node('p',`Виза ${card.visa}`));
    if(card.entry_conditions)description.append(node('p',`Условия въезда: ${card.entry_conditions.toLowerCase()}`));
    const aside=node('aside',null,{class:'detail-aside'});const weather=node('section',null,{class:'panel climate'});weather.append(node('h2','Климат'));
    const label=node('label','Месяц');const select=node('select',null,{'aria-label':'Месяц'});months.forEach((name,i)=>select.append(node('option',name,{value:i+1})));select.value=month;select.addEventListener('change',()=>renderCard(id,Number(select.value)));label.append(select);weather.append(label,node('p','Средние значения за 10 лет. Учебные данные.',{class:'hint'}));
    const metrics=node('div',null,{class:'climate-metrics'});metrics.append(node('strong',`${climate.temperature_c} °C`),node('strong',`${climate.precipitation_mm} мм`));weather.append(metrics);aside.append(weather);
    if(price){const calculation=node('section',null,{class:'panel calculation','data-price':''});calculation.append(node('h2','Расчёт поездки'),node('p',`${session.query.departure} — ${session.query.return_date} · ${price.days} дней · ${session.query.travelers} человека`),node('p',`Перелёт туда-обратно: ${money(price.flights_rub/session.query.travelers)} × ${session.query.travelers} = ${money(price.flights_rub)}`),node('p',`На месте: ${money(card.daily_rub)} × ${price.days} дней × ${session.query.travelers} = ${money(price.living_rub)}`),node('p',`Итого: ${money(price.total_rub)}`,{class:'price'}),node('p','Оценка, не цена покупки',{class:'hint'}));aside.append(calculation);}
    else if(card.available)aside.append(action('Посчитать в подборе','/',()=>navigate('/')));
    layout.append(description,aside);app.append(layout);
  }catch(error){if(revision!==operation||error.name==='AbortError')return;app.replaceChildren();if(error.status===404){app.append(title('404','Направление не найдено'),action('К подбору','/',()=>navigate('/')));}else failure('Не удалось загрузить направление',()=>renderCard(id,month));}
}
function render() {
  if(location.pathname==='/results')renderResults();
  else if(location.pathname.startsWith('/destinations/'))renderCard(decodeURIComponent(location.pathname.split('/')[2]));
  else renderForm();
  window.scrollTo(0,0);
}
window.addEventListener('popstate',render);
render();
