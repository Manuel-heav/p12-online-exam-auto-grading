import path from 'node:path';
import { pathToFileURL } from 'node:url';

const workspaceDir=process.cwd();
process.env.RUNTIME_NODE_MODULES='/Users/amanuael/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const skillDir='/Users/amanuael/.codex/plugins/cache/openai-primary-runtime/presentations/26.1213.12000/skills/presentations';
const {finalizePresentation}=await import(pathToFileURL(path.join(skillDir,'container_tools/artifact_tool_utils.mjs')).href);
const result=await finalizePresentation({
  workspaceDir,
  candidatePath:path.join(workspaceDir,'docs/.presentation-draft/candidate.pptx'),
  finalPath:path.join(workspaceDir,'docs/p12-presentation.pptx'),
  pythonExecutable:'/Users/amanuael/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3',
  integrityValidatorPath:path.join(skillDir,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skillDir,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],
  explicitTotalSlideCount:10,
  fontPolicy:{basis:'design',families:['Arial']},
  verifyArtifactToolImport:true,
  receiptPath:path.join(workspaceDir,'.codex-finalizer/presentation-validation.json'),
});
console.log(result);
