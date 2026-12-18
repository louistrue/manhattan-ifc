import {validateCommand} from '@ifc-lite/cli/dist/commands/validate.js'
await validateCommand(['Manhattan.ifc','--json'])
process.stdout.write('',()=>process.exit(process.exitCode??0))
