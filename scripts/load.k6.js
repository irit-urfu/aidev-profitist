import http from 'k6/http';
import {check, sleep} from 'k6';
import {Counter} from 'k6/metrics';
const serverErrors = new Counter('server_5xx');
export const options = {
  stages:[{duration:'1m',target:50},{duration:'5m',target:50}],
  thresholds:{'http_req_duration{endpoint:search}':['p(95)<1000'],
              'http_req_duration{endpoint:card}':['p(95)<1000'],
              http_req_failed:['rate==0'],checks:['rate==1'],server_5xx:['count==0']},
};
export default function(){
  const query={city:'Екатеринбург',departure:'2027-01-30',return_date:'2027-02-08',today:'2027-01-15',travelers:2,budget_rub:300000};
  const search=http.post('http://127.0.0.1:8000/api/search',JSON.stringify(query),{headers:{'Content-Type':'application/json'},tags:{endpoint:'search'}});
  serverErrors.add(search.status>=500?1:0);
  check(search,{'search status 200':r=>r.status===200,'200 published results':r=>{try{return r.json('results').length===200;}catch{return false;}}});
  const card=http.get('http://127.0.0.1:8000/api/destinations/load-199?month=7',{tags:{endpoint:'card'}});
  serverErrors.add(card.status>=500?1:0);
  check(card,{'card status 200':r=>r.status===200});
  sleep(1);
}
