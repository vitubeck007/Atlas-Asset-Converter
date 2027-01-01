// Exercita o Atlas compilado em um navegador de teste sem janela.
const {spawn} = require("node:child_process");
const fs = require("node:fs/promises");
const path = require("node:path");
const {chromium} = require("playwright-core");

async function address(app) {
  return new Promise((resolve, reject) => {
    let output = "";
    const timer = setTimeout(() => reject(Error("Atlas não iniciou em 25 segundos")), 25000);
    app.once("error", reject);
    app.once("exit", code => {clearTimeout(timer); reject(Error("Atlas encerrou: "+code+"\n"+output));});
    app.stdout.on("data", chunk => {
      output += chunk.toString();
      const match = output.match(/http:\/\/127\.0\.0\.1:\d+\/[\w-]+\//);
      if (match) {clearTimeout(timer); resolve(match[0]);}
    });
  });
}

async function run() {
  const executable = path.resolve(process.argv[2]);
  const folder = path.resolve(process.argv[3]);
  const samples = JSON.parse(await fs.readFile(path.join(path.dirname(executable),"examples","Inventario.json"),"utf8"));
  const automatic = samples.filter(row=>["objects","paths","patterns","terrain"].includes(row.ferramenta));
  const manual = samples.filter(row=>!automatic.includes(row));
  const packCount = new Set(samples.map(row=>row.ferramenta)).size;
  if (automatic.length+manual.length!==samples.length || !manual.length) throw Error("Inventário incompleto");
  if ((await fs.readdir(folder)).includes("navegador.json")) throw Error("Ensaio já registrado.");
  const runtime = await fs.mkdtemp(path.join(folder,"atlas-"));
  const record = event => fs.appendFile(path.join(runtime,"etapas.jsonl"),
    JSON.stringify({data:new Date().toISOString(),...event})+"\n");
  await record({executable,etapa:"início"});
  const app = spawn(executable, ["--sem-navegador"], {cwd: runtime, windowsHide:true,
    env:{...process.env, ATLAS_DATA_DIR:path.join(runtime,"dados")}});
  let browser, url, page;
  const errors = [];
  const stderr = [];
  app.stderr.on("data", chunk => stderr.push(chunk.toString()));
  try {
    url = await address(app);
    browser = await chromium.launch({headless:true,executablePath:process.argv[4],
      args:["--disable-background-networking","--disable-sync"]});
    page = await browser.newPage({viewport:{width:1440,height:950}});
    page.setDefaultTimeout(30000);
    page.on("pageerror", err => errors.push(err.message));
    await page.route("**/*",r=>{if(r.request().url().startsWith(url))return r.continue();errors.push(r.request().url());return r.abort()})
    await page.goto(url);
    await page.click("#language");
    await page.waitForSelector("html[lang=pt-BR] #language:enabled");
    await page.getByRole("button",{name:"Adicionar biblioteca",exact:true}).click();
    await page.locator("#newName").fill("Ensaio nativo");
    await page.locator("#folder").fill(path.join(path.dirname(executable),"examples","Amostras"));
    await page.getByRole("button",{name:"Adicionar e simular"}).click();
    await page.getByRole("button",{name:"Revisar pendências"}).click();

    const relative = file => file.caminho.split("/").slice(1).join("/");
    const total = samples.reduce((sum,row)=>sum+row.arquivos.length,0);
    await page.waitForFunction(n=>document.querySelectorAll("button.card").length===n,total-automatic.length);
    const reviewed = [];
    let rejectedDuplicate = false;
    for (const sample of manual) {
      const file = relative(sample.arquivos[0]);
      await page.locator("button.card").filter({has:page.locator("img")})
        .and(page.locator("button[title="+JSON.stringify(file)+"]")).click();
      await page.locator("#assign").selectOption(sample.ferramenta);
      await page.locator("#native-name").fill(sample.amostra);
      const parts = sample.arquivos.slice(1).map(relative);
      for (const part of parts) {
        const suffix = parts.length===1 ? "" : "-"+path.parse(part).name;
        await page.waitForFunction(({expected,suffix}) =>
          document.getElementById("native-component"+suffix)?.value===expected &&
          document.querySelector("#native-preview"+suffix+" img")?.naturalWidth>0,{expected:part,suffix});
      }
      if (sample.ferramenta==="roofs" && !rejectedDuplicate) {
        const hip = page.locator("#native-component-hip");
        const original = await hip.inputValue();
        await hip.fill(await page.locator("#native-component-ridge").inputValue());
        await page.getByRole("button",{name:"Salvar rascunho",exact:true}).click();
        await page.locator("#toast.error").filter({hasText:"diferente"}).waitFor();
        rejectedDuplicate = true;
        await hip.fill(original);
        await hip.blur();
        await page.waitForFunction(()=>document.querySelector("#native-preview-hip img")?.naturalWidth>0);
        await hip.scrollIntoViewIfNeeded();
        await page.locator("#detail").screenshot({path:path.join(runtime,"telhado.png")});
      }
      await page.getByRole("button",{name:"Salvar rascunho",exact:true}).click();
      await page.locator("button.card[title="+JSON.stringify(file)+"]").waitFor({state:"hidden"});
      reviewed.push(sample.amostra);
      await record({etapa:"rascunho",amostra:sample.amostra,partes:parts});
    }
    await page.getByRole("button",{name:"Simular alterações",exact:true}).click();
    await page.getByRole("heading",{name:"Resultado da simulação"}).waitFor();
    const summary = Object.fromEntries(await page.locator("dialog .line").evaluateAll(
      rows=>rows.map(row=>[row.firstElementChild.textContent,Number(row.lastElementChild.textContent)])));
    await record({etapa:"simulação",summary});
    if (summary["A revisar"]!==0 || summary["Texturas a gerar"]!==total ||
        summary["Pacotes a gerar"]!==packCount) throw Error(JSON.stringify(summary));
    await page.getByRole("button",{name:"Gerar revisão privada",exact:true}).click();
    await page.getByRole("button",{name:"Ver pacotes",exact:true}).click({timeout:120000});
    await page.locator("#all").check();
    await page.getByRole("button",{name:"Exportar seleção",exact:true}).click();
    await page.getByRole("button",{name:"Exportar cópias",exact:true}).click();
    await page.getByRole("heading",{name:"Exportação concluída"}).waitFor();
    const exported = await page.locator("dialog .path").textContent();
    const files = (await fs.readdir(exported)).filter(file=>file.endsWith(".dungeondraft_pack"));
    if (files.length!==packCount || errors.length) throw Error(JSON.stringify({files,errors}));
    const evidence = {interface:true,sem_janela:true,amostras:samples.length,pacotes:files.length,executable,
      automaticas:automatic.map(row=>row.amostra),rascunhos:reviewed,duplicata_recusada:rejectedDuplicate,summary,
      exportacao:exported,arquivos:files,erros:errors,perfil:runtime};
    await fs.writeFile(path.join(folder,"navegador.json"),JSON.stringify(evidence,null,2),{flag:"wx"});
    console.log(JSON.stringify(summary));
  } catch(error) {
    await record({etapa:"falha",erro:error.message});
    if(page) await page.screenshot({path:path.join(runtime,"falha.png")}).catch(()=>{});
    throw error;
  } finally {
    if(browser) await browser.close();
    if(url) await fetch(url+"api",{method:"POST",headers:{Origin:new URL(url).origin,"Content-Type":"application/json"},
      body:JSON.stringify({action:"quit"})}).catch(()=>{});
    if(app.exitCode===null) await new Promise(resolve=>app.once("exit",resolve));
    if(app.exitCode!==0) throw Error("Atlas exit "+app.exitCode);
    if(stderr.length) await fs.writeFile(path.join(runtime,"stderr.log"),stderr.join(""));
  }
}
run().catch(err=>{console.error(err);process.exitCode=1;});
