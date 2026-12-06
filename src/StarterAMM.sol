// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IAMM} from "./IAMM.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/// @title Starter AMM: constant product (x·y = k), no fee
/// @notice A starting point. Copy and modify this file to implement your own AMM.
contract StarterAMM is IAMM {
    using SafeERC20 for IERC20;

    address private tokenX;
    address private tokenY;
    uint256 private reserveX;
    uint256 private reserveY;

    constructor() {}

    function initialize(address _tokenX, address _tokenY, uint256 initialReserveX, uint256 initialReserveY) external {
        tokenX = _tokenX;
        tokenY = _tokenY;
        reserveX = initialReserveX;
        reserveY = initialReserveY;
    }

    function swap(uint256 amountIn, bool isTokenX) external returns(uint256 amountOut) {
        uint256 k = reserveX * reserveY;

        if (isTokenX) {
            amountOut = reserveY - k / (reserveX + amountIn);
            reserveX += amountIn;
            reserveY -= amountOut;
            IERC20(tokenX).safeTransferFrom(msg.sender, address(this), amountIn);
            IERC20(tokenY).safeTransfer(msg.sender, amountOut);
        } else {
            amountOut = reserveX - k / (reserveY + amountIn);
            reserveY += amountIn;
            reserveX -= amountOut;
            IERC20(tokenY).safeTransferFrom(msg.sender, address(this), amountIn);
            IERC20(tokenX).safeTransfer(msg.sender, amountOut);
        }
    }
}
