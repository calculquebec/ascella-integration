# Logical Components

This document identifies the logical components of the architecture for integrating Ascella into Calcul Québec's infrastructure. The logical components identified here are derived from the workflow and actors/actions approaches, then are assigned user stories to demonstrate their relevance to the overall architecture. The logical components are then mapped to physical components in the subsequent document, "Identification of Physical Components".

## Workflow

### External Researchers

1. User connects to Quandela's cloud platform using their existing credentials --> `cloud.quandela.com`
2. User submits a quantum computing job to Ascella through Quandela's cloud platform --> `cloud.quandela.com`
3. Quandela's cloud platform forwards the job to Calcul Québec's HPC infrastructure, where Ascella is hosted --> `Cloud Scheduler`
4. Ascella's server receives the job for execution without scheduling --> `Ascella Tunnel`
5. Ascella executes the job and returns the results to the user --> `Ascella`
6. Quandela's cloud platform receives the results and presents them to the user --> `Ascella Tunnel`
7. User receives the results of the quantum computing job through Quandela's cloud platform --> `cloud.quandela.com`

### Internal Researchers

1. User connects to Calcul Québec's HPC infrastructure through SSH and accesses a login node --> `Login Node`
2. User submits a quantum or hybrid computing job using Slurm --> `Slurm` or `sbatch`
3. Slurm allocates resources for the job --> `Slurm` or `slurmd`
4. Slurm launches the job on the allocated classical resources --> `Compute Node`
5. Slurm authenticates itself to Ascella's server --> `Ascella Server` or `token`
6. Slurm submits interactive quantum computing jobs on Ascella --> `Ascella Server`
7. Ascella executes the quantum computing job and returns the results to the user --> `Ascella`
8. User can consult the results of the quantum or hybrid computing job in Slurm's output files --> `output files`

## Actors/Actions

### External Researcher Actor

- Writes a quantum computing algorithm --> `Perceval Python package`
- Authenticates to Quandela's cloud platform using existing credentials --> `cloud.quandela.com`
- Submits a quantum computing job to Ascella through Quandela's cloud platform --> `cloud.quandela.com`
- Receives the results of the quantum computing job through Quandela's cloud platform --> `cloud.quandela.com`

### Internal Researcher Actor

- Authenticates to Calcul Québec's HPC infrastructure through SSH and accesses a login node --> `Login Node`
- Writes a quantum or hybrid computing algorithm --> `Perceval Python package`
- Bundles the quantum or hybrid computing algorithm into a Slurm job script --> `batch script`
- Submits a quantum or hybrid computing job using Slurm --> `Slurm` or `sbatch`
- Receives the results of the quantum or hybrid computing job in Slurm's output files --> `output files`
- Cancels the quantum or hybrid computing job using Slurm's commands --> `Slurm` or `scancel`
- Checks the status of the quantum or hybrid computing job using Slurm's commands --> `Slurm` or `sq`
- Retrieves the results of the quantum or hybrid computing job --> `output files`

### System Actor

- Authenticates to Ascella's server --> `Ascella Server` or `token`
- Allocates quantum computing resources for a job --> `Slurm` or `slurmd`
- Receives and coordinate the execution of quantum computing jobs on Ascella --> `Ascella Server`
- Executes the quantum circuits and returns the results --> `Ascella`
- Allocates classical computing resources for a job --> `Slurm` or `slurmd`
- Executes the classical computing tasks and returns the results --> `Compute Node`
- Serves metadata on Ascella's capabilities and status to the user --> `Ascella Server` or `Ascella API`

###

List of Logical Components:
- `Perceval Python package`
- `cloud.quandela.com`
- `Login Node`
- `batch script`
- `Slurm`
- `sbatch`
- `sq`
- `output files`
- `scancel`
- `Ascella Server`
- `token`
- `slurmd`
- `Ascella`
- `Compute Node`
- `Ascella API`


## Table of logical components attached to user stories

| User Story | Logical Component |
|------------|------------------|
| US000: as a researcher, I want to write a quantum computing algorithm destined for photonic hardware | `Perceval Python package` |
| US001 : as an external researcher, I want to authenticate myself on Quandela's cloud platform using my existing credentials, so that I can access Ascella without needing a new account | `cloud.quandela.com` |
| US002 : as an internal researcher, I want to authenticate myself on Calcul Québec's HPC infrastructure using my existing credentials, so that I can access Ascella without needing a new account | `Login Node` |
| US003 : as an internal researcher, I want to define a quantum or hybrid computing job by specifying the required resources and a script. | `batch script` |
| US004 : as an internal researcher, I want to submit a quantum or hybrid computing job to Ascella using Calcul Québec's scheduler. | `Slurm` or `sbatch` |
| US005 : as an internal researcher, I want to check the status of my quantum or hybrid computing job using Calcul Québec's scheduler. | `Slurm` or `sq` |
| US006 : as an internal researcher, I want to retrieve the results of my quantum or hybrid computing job from Calcul Québec's scheduler. | `output files` |
| US007 : as an internal researcher, I want to cancel my quantum or hybrid computing job using Calcul Québec's scheduler. | `Slurm` or `scancel` |
| US008 : as the Slurm scheduler, I want to allocate quantum computing resources for a job. | `Slurm` or `slurmd` |
| US009 : as the Slurm scheduler, I want to submit quantum computing jobs to Ascella. | `Ascella Server` |
| US010 : as the Slurm scheduler, I want to query Ascella's server for a temporal token to authenticate the job submission. | `token` |
| US011 : as the Slurm scheduler, I want to retrieve the results of quantum computing jobs from Ascella. | `Ascella Server` |
| US012 : as the Slurm scheduler, I want to coordinate the allocation of classical computing resources for a hybrid computing job. | `Slurm` or `slurmd` |
