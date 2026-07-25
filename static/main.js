// 全局状态
let allItems = [], favIds = [], batchMode = false, selectedBatchIds = new Set();

// ===== 主题 =====
function applyTheme(c){
  var r=document.documentElement.style;
  r.setProperty('--bg',c.bg);r.setProperty('--card',c.card);
  r.setProperty('--accent',c.accent);r.setProperty('--accent2',c.accent2);
  r.setProperty('--text',c.text);r.setProperty('--sub',c.sub);
  r.setProperty('--border',c.line);r.setProperty('--danger',c.danger);
  r.setProperty('--success',c.success);r.setProperty('--ai',c.ai);
  r.setProperty('--accent-light',c.ai_light);
  r.setProperty('--sunlight',c.sunlight);r.setProperty('--sky',c.sky);
  r.setProperty('--forest',c.forest);r.setProperty('--totoro',c.totoro);
  r.setProperty('--online',c.online);r.setProperty('--offline',c.offline);
}

// ===== Toast =====
function toast(m){
  var t=document.getElementById('toast');
  t.textContent=m;t.classList.add('show');
  clearTimeout(t._t);t._t=setTimeout(function(){t.classList.remove('show')},2000);
}

// ===== 搜索折叠 =====
function toggleSearch(){
  var el=document.getElementById('searchRow');
  el.classList.toggle('hidden');
}

// ===== Tab 切换 =====
function switchTab(tab){
  document.querySelectorAll('.bn-btn').forEach(function(b){
    b.classList.toggle('active',b.dataset.tab===tab);
  });
  document.querySelectorAll('.panel').forEach(function(p){p.classList.add('hidden')});
  var panel=document.getElementById('panel-'+tab);
  if(panel)panel.classList.remove('hidden');
  if(tab==='wardrobe')loadItems();
  if(tab==='fav')loadFav();
  if(tab==='stats')loadStats();
}

// ===== 加载衣物 =====
function loadItems(){
  var cat=document.getElementById('catFilter').value;
  var sea=document.getElementById('seaFilter').value;
  var q=document.getElementById('searchInput').value.trim();
  var url=q?'/api/items/search?q='+encodeURIComponent(q):
    '/api/items?category='+encodeURIComponent(cat)+'&season='+encodeURIComponent(sea);
  fetch(url).then(function(r){return r.json()}).then(function(data){
    allItems=data;
    renderGrid(data,'clothingGrid');
    updateSidebar();
  });
}

function loadFav(){
  fetch('/api/favorites').then(function(r){return r.json()}).then(function(d){
    renderGrid(d.items,'favGrid');
  });
}

// ===== 渲染网格 =====
function renderGrid(list,gridId){
  var grid=document.getElementById(gridId);
  if(!grid)return;
  grid.innerHTML='';
  if(!list.length){
    grid.innerHTML='<div class="empty">暂无衣物</div>';
    document.getElementById('itemCount').textContent='';
    return;
  }
  if(gridId==='clothingGrid'){
    document.getElementById('itemCount').textContent='共 '+list.length+' 件';
  }
  list.forEach(function(item){
    var card=document.createElement('div');
    card.className='item-card';
    if(selectedBatchIds.has(item.id))card.classList.add('selected');
    var imgHtml='';
    if(item.image){
      var src=item.image.startsWith('http')?item.image:'/uploads/'+item.image;
      imgHtml='<img src="'+src+'" loading="lazy">';
    }else{
      imgHtml='<div class="no-img">W</div>';
    }
    var isFav=favIds.indexOf(item.id)>=0;
    card.innerHTML=imgHtml+
      (isFav?'<div class="fav-dot">*</div>':'')+
      '<div class="info">'+
        '<div class="name">'+esc(item.name)+'</div>'+
        '<div class="meta">'+item.category+' · '+item.season+(item.brand?' · '+item.brand:'')+'</div>'+
      '</div>'+
      '<div class="acts">'+
        '<button onclick="event.stopPropagation();openItemModal(\''+item.id+'\')">编辑</button>'+
        '<button class="fav" onclick="event.stopPropagation();toggleFav(\''+item.id+'\')">'+(isFav?'取消':'收藏')+'</button>'+
        '<button onclick="event.stopPropagation();deleteItem(\''+item.id+'\')" style="color:var(--danger)">删</button>'+
      '</div>';
    if(batchMode){
      card.onclick=function(){
        if(selectedBatchIds.has(item.id))selectedBatchIds.delete(item.id);
        else selectedBatchIds.add(item.id);
        renderGrid(list,gridId);
      };
    }
    grid.appendChild(card);
  });
}

// ===== 收藏 =====
function refreshFavIds(){
  fetch('/api/favorites/ids').then(function(r){return r.json()}).then(function(d){
    favIds=d.ids;
    document.getElementById('sm-favs').textContent=favIds.length;
  });
}
function toggleFav(id){
  fetch('/api/favorites/toggle/'+id,{method:'POST'}).then(function(){
    refreshFavIds();loadItems();loadFav();
  });
}

// ===== 弹窗 =====
function openItemModal(editId){
  document.getElementById('itemOverlay').classList.remove('hidden');
  document.getElementById('modalTitle').textContent=editId?'编辑衣物':'新增衣物';
  document.getElementById('editId').value=editId||'';
  document.getElementById('itemName').value='';
  document.getElementById('itemBrand').value='';
  document.getElementById('imgUrl').value='';
  document.getElementById('imgFile').value='';
  document.getElementById('imgPreviewWrap').classList.add('hidden');
  loadBrandHistory();
  if(editId){
    var item=allItems.find(function(x){return x.id===editId});
    if(item){
      document.getElementById('itemName').value=item.name;
      document.getElementById('itemBrand').value=item.brand||'';
      document.getElementById('itemCat').value=item.category;
      document.getElementById('itemSea').value=item.season;
      if(item.image)previewImg(item.image);
    }
  }
}
function closeModal(){document.getElementById('itemOverlay').classList.add('hidden')}

document.getElementById('imgFile').onchange=function(e){
  var f=e.target.files[0];if(!f)return;
  var fd=new FormData();fd.append('file',f);
  fetch('/api/upload',{method:'POST',body:fd}).then(function(r){return r.json()}).then(function(d){
    if(d.filename){document.getElementById('imgUrl').value=d.filename;previewImg(d.filename);}
  });
};
function previewImg(src){
  document.getElementById('imgPreview').src=src.startsWith('http')?src:'/uploads/'+src;
  document.getElementById('imgPreviewWrap').classList.remove('hidden');
}

function saveItem(){
  var id=document.getElementById('editId').value;
  var payload={
    name:document.getElementById('itemName').value.trim(),
    brand:document.getElementById('itemBrand').value.trim(),
    category:document.getElementById('itemCat').value,
    season:document.getElementById('itemSea').value,
    image:document.getElementById('imgUrl').value.trim()
  };
  if(!payload.name)return toast('名称不能为空');
  var url=id?'/api/items/'+id:'/api/items';
  var method=id?'PUT':'POST';
  fetch(url,{method:method,headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
    .then(function(r){return r.json()}).then(function(d){
      if(d.error)toast(d.error);
      else{closeModal();loadItems();toast('已保存')}
    });
}

function deleteItem(id){
  if(!confirm('确定删除？'))return;
  fetch('/api/items/'+id,{method:'DELETE'}).then(function(){
    loadItems();loadFav();toast('已删除');
  });
}

// ===== 批量操作 =====
function batchDeleteBtn(){
  batchMode=!batchMode;
  selectedBatchIds.clear();
  document.getElementById('batchActions').style.display=batchMode?'':'none';
  document.getElementById('batchBtn').textContent=batchMode?'取消批量':'批量管理';
  loadItems();
}
function confirmBatchDelete(){
  if(selectedBatchIds.size===0)return toast('未选中衣物');
  if(!confirm('确定删除选中的 '+selectedBatchIds.size+' 件？'))return;
  var count=selectedBatchIds.size;
  fetch('/api/items/batch-delete',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({ids:Array.from(selectedBatchIds)})
  }).then(function(){
    batchMode=false;selectedBatchIds.clear();
    document.getElementById('batchActions').style.display='none';
    document.getElementById('batchBtn').textContent='批量管理';
    loadItems();toast('已删除 '+count+' 件');
  });
}

// ===== 设置 =====
function openSettings(){
  document.getElementById('setOverlay').classList.remove('hidden');
}
function closeSettingModal(){
  document.getElementById('setOverlay').classList.add('hidden');
}
function saveTheme(){
  var t=document.getElementById('themeSel').value;
  fetch('/api/theme',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({theme:t})
  }).then(function(r){return r.json()}).then(function(d){
    if(d.ok){applyTheme(d.colors);toast('主题已切换')}
  });
}
function saveAIConfig(){
  fetch('/api/config',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      api_base:document.getElementById('apiBase').value.trim(),
      api_key:document.getElementById('apiKey').value.trim(),
      model:document.getElementById('apiModel').value.trim()
    })
  }).then(function(r){return r.json()}).then(function(d){
    if(d.ok)toast('配置已保存');
  });
}

// 导入导出
function exportData(){
  fetch('/api/export').then(function(r){return r.json()}).then(function(data){
    var a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    a.download='wardrobe_backup.json';a.click();
  });
}
function openImport(){document.getElementById('importFile').click()}
document.getElementById('importFile').onchange=function(e){
  var f=e.target.files[0];if(!f)return;
  var reader=new FileReader();
  reader.onload=function(ev){
    var text=ev.target.result;
    fetch('/api/import',{method:'POST',headers:{'Content-Type':'application/json'},body:text})
      .then(function(r){return r.json()}).then(function(d){
        if(d.ok){loadItems();toast('已导入 '+d.count+' 件')}
      });
  };
  reader.readAsText(f);
};

// ===== 天气 =====
var gWeather='';
function fetchWeather(){
  var city=document.getElementById('cityInput').value.trim()||'北京';
  localStorage.setItem('w_city',city);
  var info=document.getElementById('weatherInfo');
  info.textContent='查询中...';
  fetch('/api/weather?city='+encodeURIComponent(city)).then(function(r){return r.json()}).then(function(d){
    if(d.error){info.textContent=d.error;gWeather='';}
    else{gWeather=d.text;info.textContent=d.text;}
  });
}
// ===== AI =====
function getOutfitSuggest(){
  var text=document.getElementById('aiPrompt').value.trim();
  if(!text)return toast('请输入需求');
  var box=document.getElementById('aiOutResult');
  box.textContent='天气感知中...';
  // 如果没有天气数据，自动查一次
  if(!gWeather){
    var city=document.getElementById('cityInput').value.trim()||'北京';
    fetch('/api/weather?city='+encodeURIComponent(city)).then(function(r){return r.json()}).then(function(d){
      if(!d.error)gWeather=d.text;
      doOutfit(text,box);
    });
  }else{doOutfit(text,box);}
}
function doOutfit(text,box){
  box.textContent='思考中...';
  fetch('/api/outfit',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({text:text,style:document.getElementById('styleSel').value,weather:gWeather})
  }).then(function(r){return r.json()}).then(function(d){
    box.textContent=d.reply||d.error||'未知错误';
  });
}

function sendChat(){
  var input=document.getElementById('chatInput');
  var text=input.value.trim();if(!text)return;
  var box=document.getElementById('chatBox');
  box.innerHTML+='<div class="chat-item chat-user">'+esc(text)+'</div>';
  input.value='';box.scrollTop=box.scrollHeight;
  fetch('/api/chat/stream',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({text:text})
  }).then(function(resp){
    var reader=resp.body.getReader();
    var decoder=new TextDecoder();
    var div=document.createElement('div');
    div.className='chat-item chat-ai';
    box.appendChild(div);
    function read(){
      reader.read().then(function(r){
        if(r.done)return;
        var chunk=decoder.decode(r.value,{stream:true});
        var lines=chunk.split('\n');
        lines.forEach(function(line){
          if(line.startsWith('data: ')){
            var raw=line.slice(6);
            if(raw==='[DONE]')return;
            try{var j=JSON.parse(raw);if(j.c)div.innerHTML+=j.c}catch(e){}
          }
        });
        box.scrollTop=box.scrollHeight;
        read();
      });
    }
    read();
  });
}

// ===== 统计 =====
function loadStats(){
  fetch('/api/stats').then(function(r){return r.json()}).then(function(data){
    var box=document.getElementById('statsBox');
    var maxC=0;for(var k in data.categories){if(data.categories[k]>maxC)maxC=data.categories[k];}
    var maxS=0;for(var k in data.seasons){if(data.seasons[k]>maxS)maxS=data.seasons[k];}
    var html='<div class="stat-card"><h3>总计：'+data.total+' 件</h3></div>';
    html+='<div class="stat-card"><h3>类别分布</h3>';
    for(var c in data.categories){
      var p=maxC?Math.round(data.categories[c]/maxC*100):0;
      html+='<div class="bar-row"><span class="label">'+c+'</span><div class="bar"><div class="fill" style="width:'+p+'%"></div></div><span class="num">'+data.categories[c]+'</span></div>';
    }
    html+='</div>';
    html+='<div class="stat-card"><h3>季节分布</h3>';
    for(var s in data.seasons){
      var ps=maxS?Math.round(data.seasons[s]/maxS*100):0;
      html+='<div class="bar-row"><span class="label">'+s+'</span><div class="bar"><div class="fill" style="width:'+ps+'%"></div></div><span class="num">'+data.seasons[s]+'</span></div>';
    }
    html+='</div>';
    box.innerHTML=html;
  });
}

// ===== 侧边栏 =====
function updateSidebar(){
  fetch('/api/stats').then(function(r){return r.json()}).then(function(data){
    document.getElementById('sm-total').textContent=data.total;
    var cats=0;for(var k in data.categories)cats++;
    document.getElementById('sm-cats').textContent=cats;
  });
  fetch('/api/favorites').then(function(r){return r.json()}).then(function(d){
    var items=d.items||[];
    document.getElementById('sm-favs').textContent=items.length;
    var html='';
    items.slice(0,5).forEach(function(i){
      var src=i.image?(i.image.startsWith('http')?i.image:'/uploads/'+i.image):'';
      html+='<div class="fp-item" onclick="openItemModal(\''+i.id+'\')">'+
        (src?'<img src="'+src+'">':'<span style="width:32px;height:32px;border-radius:8px;background:var(--accent-light);display:flex;align-items:center;justify-content:center;font-size:12px">W</span>')+
        '<span>'+esc(i.name)+'</span></div>';
    });
    document.getElementById('fav-preview').innerHTML=html||'<span style="font-size:11px;color:var(--sub)">暂无收藏</span>';
  });
}

// ===== 品牌历史 =====
function loadBrandHistory(){
  var c=document.getElementById('brand-suggestions');if(!c)return;
  fetch('/api/brands').then(function(r){return r.json()}).then(function(brands){
    var cur=document.getElementById('itemBrand').value.trim();
    if(!brands||!brands.length){c.innerHTML='';return;}
    var seen=new Set(),unique=[];
    brands.forEach(function(b){if(!seen.has(b.brand)){seen.add(b.brand);unique.push(b.brand)}});
    unique=unique.slice(0,12);
    c.innerHTML='<span class="brand-suggestions-label">历史品牌</span>'+
      unique.map(function(b){
        var active=cur===b;
        return '<span class="brand-chip'+(active?' used':'')+'" onclick="selectBrand(\''+b.replace(/'/g,"\\'")+'\')">'+(active?'* ':'')+esc(b)+'</span>';
      }).join('');
  }).catch(function(){c.innerHTML='';});
}
function selectBrand(brand){
  document.getElementById('itemBrand').value=brand;
  loadBrandHistory();
}

// ===== 登出 =====
function logout(){
  fetch('/api/logout',{method:'POST'}).then(function(){location.href='/';});
}

// ===== 工具 =====
function esc(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML;}

// ===== 初始化 =====
(function(){
  refreshFavIds();
  loadItems();
  fetch('/api/themes').then(function(r){return r.json()}).then(function(d){
    document.getElementById('themeSel').value=d.current;
  });
  fetch('/api/config').then(function(r){return r.json()}).then(function(d){
    document.getElementById('apiBase').value=d.api_base||'';
    document.getElementById('apiKey').value=d.api_key||'';
    document.getElementById('apiModel').value=d.model||'';
  });
  // 天气：加载保存的城市 + 自动查询
  var savedCity=localStorage.getItem('w_city');
  if(savedCity)document.getElementById('cityInput').value=savedCity;
  fetchWeather();
})();
