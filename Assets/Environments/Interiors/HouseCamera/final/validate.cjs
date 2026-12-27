// Run with the path to the project's local Khronos gltf-validator package.
const fs = require('node:fs');
const path = require('node:path');
const validator = require(path.resolve(process.argv[2] || "node_modules/gltf-validator"));
(async () => {
    const report = [];
    for(let i=0; i<3; i++){
        const name = "SM_HouseCamera_LOD"+i+".glb";
        const model = fs.readFileSync(path.join(__dirname,name));
        const result = await validator.validateBytes(new Uint8Array(model),{uri:name});
        console.log(name, result.issues);
        report.push(result);
        if(result.issues.numErrors || result.issues.numWarnings) process.exitCode = 1;
    }
    fs.writeFileSync(path.join(__dirname,"khronos.json"),JSON.stringify(report,null,2));
})();
