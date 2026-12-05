/* Fictional, browser-local presentation data. No network or production database. */
window.EP_DATA = (() => {
  const barangays = ['Apoaporawan','Apoc-apoc','Apurawan','Barake','Cabigaan','Culandanum','Gogognan','Iraan','Isaub','Jose Rizal','Mabini','Magbabadil','Plaridel','Poblacion','Ramon Magsaysay','Sagpangan','San Juan','Tagpait','Tigman'];
  const sources = {psa:'https://psa.gov.ph/classification/psgc/barangays/1705301000',comelec:'https://www.comelec.gov.ph/php-tpls-attachments/2025NLE/2025NLE_FTSLOCAL/REG4B/PALAWAN.pdf',lgu:'https://aborlanpalawan.gov.ph/wp-content/uploads/2024/01/20-of-the-National-Tax-Allotment-Utilization2023-05-12.pdf'};
  const sourced = [
    ['Apoc-apoc','Sitio','Sitio Apis','comelec'],['Apurawan','Sitio','Sitio Bubusawin','comelec'],['Apurawan','Sitio','Sitio Daan','comelec'],['Apurawan','Sitio','Sitio Sto. Niño','comelec'],['Culandanum','Sitio','Sitio Tina','comelec'],['Iraan','Sitio','Sitio Mailigan','comelec'],['Ramon Magsaysay','Sitio','Sitio Valderama','comelec'],['San Juan','Sitio','Sitio Marikit','comelec'],['Barake','Sitio','Sitio Matug','lgu'],['Gogognan','Purok','Purok Masigasig','lgu'],['Jose Rizal','Purok','Purok Maagap','lgu'],['Jose Rizal','Street','Mabini Street (Line 10)','lgu'],['Isaub','Street','Road 7','lgu'],['Ramon Magsaysay','Street','Street 4-2','lgu'],['Magbabadil','Street','Guedang Circumferential Road','lgu'],['Poblacion','Street','Arangao Street','lgu'],['Plaridel','Street','Purok Cemetery Road','lgu'],['Tagpait','Street','Tigas Street','lgu']
  ];
  const roles = {CLIENT:'Resident',OFFICER:'Barangay Issuing Officer',TREASURY:'Municipal Treasury Officer',ADMIN:'Municipal Administrator',VERIFIER:'Verification Desk'};
  function seed() {
    const offices = barangays.map((b,i)=>({id:'office-'+i,name:'Barangay '+b,code:'ABO-BRG-'+String(i+1).padStart(3,'0'),barangay:b,address:b+', Aborlan, Palawan',active:true}));
    offices.push({id:'treasury',name:"Aborlan Municipal Treasurer's Office",code:'ABO-MTO',barangay:'',address:'Municipal Compound, Ramon Magsaysay, Aborlan, Palawan',active:true});
    const users = [
      {id:'u-resident',name:'Ana Santos',email:'resident@epacedula.example.test',role:'CLIENT',barangay:'Apurawan',purok:'Sitio Daan',street:'',address:'Sitio Daan, Apurawan',occupation:'Administrative aide',phone:'09•• ••• ••••',birthDate:'1995-05-14',sex:'Female',civilStatus:'Single',officeId:'',active:true},
      {id:'u-admin',name:'Elena Reyes',email:'admin@epacedula.example.test',role:'ADMIN',barangay:'Poblacion',officeId:'treasury',active:true},
      {id:'u-treasury',name:'Marco Cruz',email:'treasury@epacedula.example.test',role:'TREASURY',barangay:'Ramon Magsaysay',officeId:'treasury',active:true},
      {id:'u-verifier',name:'Verification Desk',email:'verifier@epacedula.example.test',role:'VERIFIER',barangay:'Poblacion',officeId:'',active:true}
    ];
    barangays.forEach((b,i)=>users.push({id:'u-officer-'+i,name:i===2?'Maria Dela Cruz':b+' Staff',email:i===2?'staff@epacedula.example.test':'staff.'+(i+1)+'@epacedula.example.test',role:'OFFICER',barangay:b,officeId:'office-'+i,active:true}));
    const apps=[], payments=[], certificates=[]; let seq=0;
    const names=['Ramon Cruz','Liza Reyes','Carlo Mendoza','Maya Flores','Jose Rivera','Nelia Torres'];
    const statuses=['Issued','Submitted','Under review','Awaiting payment','Payment submitted','Approved'];
    function add(userId,name,barangay,officeId,status,offset) {
      const id='app-'+(++seq), date='2026-'+String(1+(offset%10)).padStart(2,'0')+'-'+String(4+(offset%20)).padStart(2,'0');
      const history=[{at:date+'T09:00:00',event:status==='Draft'?'Draft saved':'Application submitted',by:name}];
      if(!['Draft','Submitted'].includes(status)) history.push({at:date+'T10:00:00',event:'Review started',by:'Issuing officer'});
      const app={id,reference:'ABR-26-'+String(seq).padStart(5,'0'),userId,name,barangay,purok:barangay==='Apurawan'?'Sitio Daan':'',street:'',address:barangay==='Apurawan'?'Sitio Daan, Apurawan':barangay+', Aborlan',officeId,purpose:offset%2?'Employment':'Personal transaction',occupation:'Employee',gross:0,salaries:180000,other:0,document:'government-id.pdf',documentType:'Government ID',submitted:status==='Draft'?'':date,created:date,status,assessment:['Draft','Submitted'].includes(status)?0:125,note:'',history};
      apps.push(app);
      if(['Issued','Approved','Payment submitted'].includes(status)) {
        const confirmed=status!=='Payment submitted';
        payments.push({id:'pay-'+seq,appId:id,receipt:'OR-2026-'+String(seq).padStart(5,'0'),amount:125,method:'Cash at issuing office',status:confirmed?'Confirmed':'Pending confirmation',date,confirmedBy:confirmed?'Issuing officer':'',attachment:'receipt.pdf'});
        history.push({at:date+'T11:00:00',event:confirmed?'Payment confirmed':'Payment details submitted',by:name});
      }
      if(['Approved','Issued'].includes(status)) history.push({at:date+'T11:30:00',event:'Application approved',by:'Issuing officer'});
      if(status==='Issued') {
        certificates.push({id:'cert-'+seq,appId:id,serial:'ABR-2026-'+String(seq).padStart(6,'0'),year:2026,issued:date,status:'Valid',officeId,reason:''});
        history.push({at:date+'T12:00:00',event:'eCedula issued',by:'Issuing officer'});
      }
    }
    barangays.forEach((b,i)=>statuses.forEach((status,j)=>add('sample-'+i+'-'+j,names[(i+j)%names.length],b,'office-'+i,status,i*6+j)));
    statuses.forEach((s,j)=>add('treasury-sample-'+j,names[j],barangays[j],'treasury',s,j+20));
    add('u-resident','Ana Santos','Apurawan','office-2','Under review',8);
    add('u-resident','Ana Santos','Apurawan','office-2','Issued',7);
    add('u-resident','Ana Santos','Apurawan','office-2','Draft',9);
    const revoked=certificates.find(c=>apps.find(a=>a.id===c.appId)?.barangay==='Poblacion');
    revoked.status='Revoked'; revoked.reason='Record replaced after a data correction.';
    const verification=certificates.slice(0,8).map((c,i)=>({id:'verify-'+i,at:'2026-10-09T'+String(9+i).padStart(2,'0')+':15:00',serial:c.serial,officeId:c.officeId,result:c.status}));
    verification.push({id:'verify-notfound',at:'2026-10-09T10:30:00',serial:'ABR-2026-999999',officeId:'',result:'Not found'});
    return {version:1,seq,users,offices,apps,payments,certificates,verification,locations:sourced.map(([b,k,n,s],i)=>({id:'loc-'+i,barangay:b,kind:k,name:n,source:sources[s],active:true})),audit:[{id:'audit-1',at:'2026-10-09T09:00:00',actor:'Elena Reyes',action:'Registry reviewed',module:'Dashboard',reference:'All offices',officeId:'treasury'}],settings:{municipality:'Aborlan',province:'Palawan',displayName:'ePACedula',serviceDescription:'Electronic Aborlan Community Tax Certificate Management and Verification System',uploadLimit:5}};
  }
  return {barangays,sources,roles,seed};
})();
