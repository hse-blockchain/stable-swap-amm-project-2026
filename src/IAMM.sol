// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Stablecoin AMM interface
interface IAMM {
    /**
     * @notice Called once, after both reserves have been transferred to the contract.
     * @param tokenX address of token X
     * @param tokenY address of token Y
     * @param initialReserveX initial amount of token X held by the contract
     * @param initialReserveY initial amount of token Y held by the contract
     */
    function initialize(address tokenX, address tokenY, uint256 initialReserveX, uint256 initialReserveY) external;

    /**
     * @notice Swap `amountX` function.
     *  This function MUST transfer `amountOut` of tokens using `IERC20` interface.
     *  Simulation will verify token balances after each swap.
     * @param amountIn input amount of tokens to swap
     * @param isTokenX determine the swap direction, `true` means swap X -> Y, `false` means swap Y -> X.
     * @return amountOut amount of result amount of tokens.
     */
    function swap(uint256 amountIn, bool isTokenX) external returns (uint256 amountOut);
}
